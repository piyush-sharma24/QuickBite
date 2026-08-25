from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Header, HTTPException, status

from app.schemas.order_schema import Order, OrderStatus
from app.models.restaurant_model import restaurant_collection
from app.models.restaurant_owner_model import restaurant_owner_collection
from app.models.order_model import order_collection
from app.models.cart_model import cart_collection
from app.utils.jwt_handle import verify_access_token

router = APIRouter(tags=["Orders"])


from app.routers.checkout import calculate_checkout_summary, CheckoutSummaryRequest
from app.models.coupon_model import coupon_collection, coupon_usage_collection
from app.models.offer_model import offer_collection


@router.post("/orders")
def place_order(order: Order):
    """
    Places a new order from user's current cart items, calculates multi-tier pricing,
    records coupon usage, updates offer stats, and empties the cart.
    """
    cart_items = list(cart_collection.find({"user_id": order.user_id}))

    if not cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cart is empty"
        )

    first_restaurant_id = cart_items[0].get("restaurant_id", "")
    if first_restaurant_id:
        try:
            rest_doc = restaurant_collection.find_one({"_id": ObjectId(first_restaurant_id)})
            if rest_doc and not rest_doc.get("is_open", True):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Sorry, {rest_doc.get('restaurant_name', 'Restaurant')} is currently closed and not accepting orders."
                )
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e

    summary_req = CheckoutSummaryRequest(user_id=order.user_id, coupon_code=order.coupon_code)
    pricing = calculate_checkout_summary(summary_req)

    items = []
    for item in cart_items:
        items.append({
            "restaurant_id": item.get("restaurant_id", ""),
            "restaurant_name": item.get("restaurant_name", ""),
            "menu_id": item.get("menu_id", ""),
            "food_name": item.get("food_name", ""),
            "image": item.get("image", ""),
            "category": item.get("category", ""),
            "price": item.get("price", 0.0),
            "quantity": item.get("quantity", 1),
            "total_price": item.get("total_price", 0.0)
        })

    order_data = {
        "user_id": order.user_id,
        "restaurant_id": items[0]["restaurant_id"],
        "restaurant_name": items[0]["restaurant_name"],
        "customer_name": order.name,
        "phone": order.phone,
        "delivery_address": order.address,
        "payment_method": order.payment_method,
        "instructions": order.instructions,
        "items": items,
        "subtotal": pricing["subtotal"],
        "auto_offer_name": pricing["auto_offer_name"],
        "auto_offer_discount": pricing["auto_offer_discount"],
        "applied_coupon_code": pricing["applied_coupon_code"],
        "coupon_discount": pricing["coupon_discount"],
        "delivery_fee": pricing["delivery_fee"],
        "packaging_fee": pricing["packaging_fee"],
        "taxes": pricing["taxes"],
        "total_amount": pricing["grand_total"],
        "status": "Pending",
        "reviewed": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    result = order_collection.insert_one(order_data)
    order_id = result.inserted_id

    if pricing["applied_coupon_code"]:
        code = pricing["applied_coupon_code"]
        coupon_usage_collection.insert_one({
            "coupon_code": code,
            "user_id": order.user_id,
            "order_id": order_id,
            "discount_amount": pricing["coupon_discount"],
            "used_at": datetime.now(timezone.utc)
        })
        coupon_collection.update_one(
            {"coupon_code": code},
            {
                "$inc": {
                    "usage_count": 1,
                    "total_discount_given": pricing["coupon_discount"],
                    "total_revenue_generated": pricing["grand_total"]
                }
            }
        )

    cart_collection.delete_many({"user_id": order.user_id})

    return {
        "message": "Order Placed Successfully",
        "order_id": str(order_id),
        "total_amount": pricing["grand_total"]
    }



@router.get("/orders/{user_id}")
def get_user_orders(user_id: str):
    """
    Retrieves all orders placed by a specific user.
    """
    orders = list(order_collection.find({"user_id": user_id}).sort("created_at", -1))

    for order in orders:
        order["_id"] = str(order["_id"])

    return orders


@router.get("/order/{order_id}")
def get_order(order_id: str):
    """
    Retrieves detailed information for a single order.
    """
    try:
        obj_id = ObjectId(order_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID format."
        )

    order = order_collection.find_one({"_id": obj_id})

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order Not Found"
        )

    order["_id"] = str(order["_id"])
    return order


ALLOWED_TRANSITIONS = {
    "Pending": ["Accepted", "Preparing", "Cancelled"],
    "Accepted": ["Preparing", "Cancelled"],
    "Preparing": ["Ready", "Cancelled"],
    "Ready": ["Picked Up", "Cancelled"],
    "Picked Up": ["Out For Delivery"],
    "Out For Delivery": ["Delivered"],
    "Delivered": [],
    "Cancelled": [],
}


@router.put("/orders/{order_id}")
def update_order_status(
    order_id: str,
    order_status: OrderStatus,
    authorization: Optional[str] = Header(None)
):
    """
    Updates the fulfillment status of an order following strict lifecycle state machine rules.
    - Validates transition legitimacy (e.g. cannot jump from Cancelled -> Pending).
    - Idempotent: redundant same-state updates return a clean 200 OK.
    - Locks terminal states: Cancelled & Delivered cannot be changed.
    - Enforces restaurant ownership if called by a restaurant token.
    - Records audit history in status_history.
    """
    try:
        obj_id = ObjectId(order_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID format."
        )

    order = order_collection.find_one({"_id": obj_id})

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order Not Found"
        )

    # Check restaurant ownership if caller provides a restaurant bearer token
    if isinstance(authorization, str) and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        payload = verify_access_token(token)
        if payload and payload.get("sub"):
            owner_id = payload.get("sub")
            try:
                owner = restaurant_owner_collection.find_one({"_id": ObjectId(owner_id)})
                if owner and owner.get("restaurant_id"):
                    owner_rest_id = str(owner.get("restaurant_id"))
                    order_rest_id = str(order.get("restaurant_id", ""))
                    if owner_rest_id != order_rest_id:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="You do not have permission to modify orders for another restaurant."
                        )
            except Exception as e:
                if isinstance(e, HTTPException):
                    raise e

    curr_status = order.get("status", "Pending")

    # 1. Idempotency: same state returns 200 without error
    if order_status.status == curr_status:
        return {
            "success": True,
            "message": f"Order is already in '{curr_status}' status.",
            "unchanged": True,
            "status": curr_status
        }

    # 2. Terminal state lock: Cancelled & Delivered are immutable
    if curr_status == "Cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update order. This order has already been cancelled and is closed."
        )

    if curr_status == "Delivered":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update order. This order has already been delivered and is completed."
        )

    # 3. State transition validity check
    allowed = ALLOWED_TRANSITIONS.get(curr_status, [])
    if order_status.status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition: Cannot change order from '{curr_status}' to '{order_status.status}'."
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    update_data = {
        "status": order_status.status,
        "updated_at": now_iso
    }

    if order_status.status == "Cancelled":
        update_data["cancelled_by"] = order_status.cancelled_by or "Restaurant"
        update_data["cancellation_reason"] = order_status.cancellation_reason or "Cancelled by Restaurant"
        update_data["cancelled_at"] = now_iso

    history_entry = {
        "from_status": curr_status,
        "to_status": order_status.status,
        "timestamp": now_iso,
        "updated_by": order_status.updated_by or order_status.cancelled_by or "System"
    }

    order_collection.update_one(
        {"_id": obj_id},
        {
            "$set": update_data,
            "$push": {"status_history": history_entry}
        }
    )

    return {
        "success": True,
        "message": f"Order status updated to {order_status.status}.",
        "status": order_status.status
    }


@router.delete("/orders/{order_id}")
def cancel_order(order_id: str):
    """
    Cancels an active order if it is in 'Pending' status (before kitchen begins preparation).
    """
    try:
        obj_id = ObjectId(order_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID format."
        )

    order = order_collection.find_one({"_id": obj_id})

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order Not Found"
        )

    curr_status = order.get("status", "Pending")

    # Idempotent if already cancelled
    if curr_status == "Cancelled":
        return {
            "success": True,
            "message": "Order is already cancelled.",
            "unchanged": True,
            "status": "Cancelled"
        }

    if curr_status == "Delivered":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order cannot be cancelled because it has already been delivered."
        )

    if curr_status != "Pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Order cannot be cancelled at this stage (currently '{curr_status}'). Kitchen is already preparing your food."
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    order_collection.update_one(
        {"_id": obj_id},
        {
            "$set": {
                "status": "Cancelled",
                "cancelled_by": "Customer",
                "cancellation_reason": "Cancelled by Customer",
                "cancelled_at": now_iso,
                "updated_at": now_iso
            },
            "$push": {
                "status_history": {
                    "from_status": curr_status,
                    "to_status": "Cancelled",
                    "timestamp": now_iso,
                    "updated_by": "Customer"
                }
            }
        }
    )

    return {
        "success": True,
        "message": "Order Cancelled Successfully."
    }



@router.get("/all-orders")
def get_all_orders():
    """
    Retrieves all orders in the database for admin viewing.
    """
    orders = list(order_collection.find().sort("created_at", -1))

    for order in orders:
        order["_id"] = str(order["_id"])

    return orders