import random
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.models.order_model import order_collection
from app.utils.delivery_auth import get_current_delivery_partner

router = APIRouter(
    prefix="/delivery",
    tags=["Delivery Partner Orders"]
)


@router.get("/orders/available")
def get_available_orders(partner=Depends(get_current_delivery_partner)):
    """
    Returns orders that are ready for pickup and not yet
    assigned to any delivery partner.
    """
    orders = list(
        order_collection.find(
            {
                "status": {"$in": ["Ready", "ready"]},
                "$or": [
                    {"delivery_partner_id": {"$exists": False}},
                    {"delivery_partner_id": None},
                    {"delivery_partner_id": ""}
                ]
            }
        ).sort("created_at", -1)
    )

    result = []
    for order in orders:
        result.append({
            "order_id": str(order["_id"]),
            "restaurant_name": order.get("restaurant_name", ""),
            "customer_name": order.get("customer_name", ""),
            "delivery_address": order.get("delivery_address", ""),
            "total_amount": order.get("total_amount", 0),
            "items": len(order.get("items", [])),
            "status": order.get("status", "")
        })

    return {
        "success": True,
        "orders": result
    }


@router.patch("/orders/{order_id}/accept")
def accept_order(order_id: str, partner=Depends(get_current_delivery_partner)):
    """
    Assigns an available order to the logged-in delivery partner.
    Atomic guard prevents two delivery partners accepting the same order.
    """
    try:
        order_object_id = ObjectId(order_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid order ID format.")

    order = order_collection.find_one({"_id": order_object_id})

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    curr_status = str(order.get("status", "")).lower()
    if curr_status in ["delivered", "cancelled"]:
        raise HTTPException(
            status_code=400,
            detail="This order cannot be accepted because it is delivered or cancelled."
        )

    if order.get("delivery_partner_id"):
        raise HTTPException(
            status_code=409,
            detail="This order has already been accepted by another delivery partner."
        )

    partner_id = partner["_id"]
    partner_name = partner.get("full_name", "Delivery Partner")

    result = order_collection.update_one(
        {
            "_id": order_object_id,
            "$or": [
                {"delivery_partner_id": {"$exists": False}},
                {"delivery_partner_id": None},
                {"delivery_partner_id": ""}
            ]
        },
        {
            "$set": {
                "delivery_partner_id": partner_id,
                "delivery_partner_name": partner_name,
                "accepted_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )

    if result.modified_count == 0:
        raise HTTPException(
            status_code=409,
            detail="This order was just accepted by another delivery partner."
        )

    return {
        "success": True,
        "message": "Order accepted successfully.",
        "order_id": order_id
    }



@router.get("/orders/active")
def get_active_orders(partner=Depends(get_current_delivery_partner)):
    """
    Orders this delivery partner has accepted but not yet delivered.
    """
    partner_id = partner["_id"]

    active_statuses = ["Accepted", "Ready", "Picked Up", "Out For Delivery"]

    orders = list(
        order_collection.find(
            {
                "delivery_partner_id": partner_id,
                "status": {"$in": active_statuses}
            }
        ).sort("accepted_at", -1)
    )

    result = []
    for order in orders:
        result.append({
            "order_id": str(order["_id"]),
            "restaurant_name": order.get("restaurant_name", ""),
            "customer_name": order.get("customer_name", ""),
            "phone": order.get("phone", "") or order.get("customer_phone", ""),
            "delivery_address": order.get("delivery_address", ""),
            "total_amount": order.get("total_amount", 0),
            "items": len(order.get("items", [])),
            "status": order.get("status", "")
            # NOTE: delivery_otp is deliberately NOT included here.
            # The delivery partner never sees the OTP — only the
            # customer sees it, on their own order details page.
        })

    return {"success": True, "orders": result}


@router.patch("/orders/{order_id}/picked-up")
def mark_picked_up(order_id: str, partner=Depends(get_current_delivery_partner)):
    """
    Marks an accepted order as Picked Up (collected from the restaurant).
    """
    try:
        order_object_id = ObjectId(order_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid order ID format.")

    order = order_collection.find_one({"_id": order_object_id})

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    if order.get("delivery_partner_id") != partner["_id"]:
        raise HTTPException(status_code=403, detail="This order is not assigned to you.")

    curr_status = str(order.get("status", "")).lower()
    if curr_status not in ["accepted", "ready"]:
        raise HTTPException(
            status_code=400,
            detail=f"Order must be in Ready status to mark as picked up (currently {order.get('status')})."
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    order_collection.update_one(
        {"_id": order_object_id},
        {
            "$set": {
                "status": "Picked Up",
                "picked_up_at": now_iso,
                "updated_at": now_iso
            },
            "$push": {
                "status_history": {
                    "from_status": order.get("status", "Ready"),
                    "to_status": "Picked Up",
                    "timestamp": now_iso,
                    "updated_by": f"Delivery Partner ({partner.get('full_name', 'Rider')})"
                }
            }
        }
    )

    return {"success": True, "message": "Order marked as Picked Up."}


@router.patch("/orders/{order_id}/out-for-delivery")
def mark_out_for_delivery(order_id: str, partner=Depends(get_current_delivery_partner)):
    """
    Marks a picked-up order as Out For Delivery, and automatically
    generates the delivery OTP at the same time. The OTP is stored on
    the order and is only ever exposed to the customer (via their own
    order details endpoint) — never returned here to the delivery
    partner. There is no separate "generate OTP" step and no resend;
    this is the single point where the OTP is created.
    """
    try:
        order_object_id = ObjectId(order_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid order ID format.")

    order = order_collection.find_one({"_id": order_object_id})

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    if order.get("delivery_partner_id") != partner["_id"]:
        raise HTTPException(status_code=403, detail="This order is not assigned to you.")

    curr_status = str(order.get("status", "")).lower()
    if curr_status != "picked up":
        raise HTTPException(
            status_code=400,
            detail=f"Order must be Picked Up before starting delivery (currently {order.get('status')})."
        )

    otp = str(random.randint(1000, 9999))
    now_iso = datetime.now(timezone.utc).isoformat()

    order_collection.update_one(
        {"_id": order_object_id},
        {
            "$set": {
                "status": "Out For Delivery",
                "out_for_delivery_at": now_iso,
                "delivery_otp": otp,
                "otp_verified": False,
                "updated_at": now_iso
            },
            "$push": {
                "status_history": {
                    "from_status": "Picked Up",
                    "to_status": "Out For Delivery",
                    "timestamp": now_iso,
                    "updated_by": f"Delivery Partner ({partner.get('full_name', 'Rider')})"
                }
            }
        }
    )

    return {
        "success": True,
        "message": "Order marked as Out For Delivery. Ask the customer for their delivery code once you arrive."
    }


@router.post("/orders/{order_id}/verify-otp")
def verify_delivery_otp(
    order_id: str,
    payload: dict,
    partner=Depends(get_current_delivery_partner)
):
    """
    Verifies the OTP the delivery partner was told by the customer
    in person. On success, marks the order Delivered.
    """
    try:
        order_object_id = ObjectId(order_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid order ID format.")

    order = order_collection.find_one({"_id": order_object_id})

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    if order.get("delivery_partner_id") != partner["_id"]:
        raise HTTPException(status_code=403, detail="This order is not assigned to you.")

    entered_otp = str(payload.get("otp", "")).strip()
    stored_otp = order.get("delivery_otp")

    if not stored_otp:
        raise HTTPException(status_code=400, detail="No delivery code exists for this order yet.")

    if entered_otp != stored_otp:
        raise HTTPException(status_code=400, detail="Incorrect code. Please check with the customer and try again.")

    now_iso = datetime.now(timezone.utc).isoformat()
    order_collection.update_one(
        {"_id": order_object_id},
        {
            "$set": {
                "status": "Delivered",
                "otp_verified": True,
                "delivered_at": now_iso,
                "updated_at": now_iso
            },
            "$push": {
                "status_history": {
                    "from_status": "Out For Delivery",
                    "to_status": "Delivered",
                    "timestamp": now_iso,
                    "updated_by": f"Delivery Partner ({partner.get('full_name', 'Rider')})"
                }
            }
        }
    )

    return {"success": True, "message": "Delivery confirmed. Order marked as Delivered."}


@router.get("/orders/history")
def get_order_history(partner=Depends(get_current_delivery_partner)):
    """
    Returns completed/delivered orders for the logged-in delivery partner.
    """
    partner_id = partner["_id"]

    orders = list(
        order_collection.find(
            {
                "delivery_partner_id": partner_id,
                "status": "Delivered"
            }
        ).sort("delivered_at", -1)
    )

    result = []
    for order in orders:
        result.append({
            "order_id": str(order["_id"]),
            "restaurant_name": order.get("restaurant_name", ""),
            "customer_name": order.get("customer_name", ""),
            "delivery_address": order.get("delivery_address", ""),
            "total_amount": order.get("total_amount", 0),
            "delivery_fee": float(order.get("delivery_fee") or order.get("partner_earning") or 40.0),
            "delivered_at": order.get("delivered_at") or order.get("updated_at") or "",
            "items": len(order.get("items", [])),
            "status": "Delivered"
        })

    return {"success": True, "orders": result}


@router.patch("/orders/{order_id}/drop")
def drop_order(order_id: str, partner=Depends(get_current_delivery_partner)):
    """
    Allows a delivery partner to release an accepted order before pickup.
    Status reverts to 'Ready' and delivery_partner_id is un-set.
    """
    try:
        order_object_id = ObjectId(order_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid order ID format.")

    order = order_collection.find_one({"_id": order_object_id})

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    if order.get("delivery_partner_id") != partner["_id"]:
        raise HTTPException(status_code=403, detail="This order is not assigned to you.")

    curr_status = str(order.get("status", "")).lower()
    if curr_status not in ["accepted", "ready"]:
        raise HTTPException(
            status_code=400,
            detail="You can only drop an order before picking it up from the restaurant."
        )

    order_collection.update_one(
        {"_id": order_object_id},
        {
            "$unset": {"delivery_partner_id": "", "delivery_partner_name": "", "accepted_at": ""},
            "$set": {"status": "Ready", "updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )

    return {"success": True, "message": "Order released back to available pool."}
