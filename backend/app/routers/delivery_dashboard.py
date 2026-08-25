from datetime import datetime, timezone, timedelta

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.utils.delivery_auth import get_current_delivery_partner
from app.models.delivery_partner_model import delivery_partner_collection

try:
    from app.models.order_model import order_collection
except ImportError:
    order_collection = None

router = APIRouter(prefix="/delivery", tags=["Delivery Dashboard"])


@router.get("/dashboard")
def delivery_dashboard(partner=Depends(get_current_delivery_partner)):
    partner_id = partner["_id"]

    today = datetime.now(timezone.utc).date()
    today_start = datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)

    today_deliveries = 0
    today_earnings = 0.0
    pending_pickups = 0
    active_order = None

    if order_collection is not None:
        q_base = {"delivery_partner_id": partner_id}

        delivered_today = list(
            order_collection.find(
                {
                    **q_base,
                    "status": "Delivered",
                    "delivered_at": {"$gte": today_start.isoformat()},
                }
            )
        )
        if not delivered_today:
            all_delivered = order_collection.find({**q_base, "status": "Delivered"})
            for o in all_delivered:
                try:
                    created = o.get("delivered_at") or o.get("created_at")
                    if isinstance(created, datetime):
                        d = created.date()
                    else:
                        d = datetime.fromisoformat(str(created).replace("Z", "+00:00")).date()
                    if d == today:
                        delivered_today.append(o)
                except Exception:
                    pass

        today_deliveries = len(delivered_today)
        today_earnings = sum(float(o.get("delivery_fee") or o.get("partner_earning") or 0) for o in delivered_today)

        pending_pickups = order_collection.count_documents(
            {
                **q_base,
                "status": {"$in": ["Accepted", "Reached Restaurant", "Picked Up", "Out for Delivery"]},
            }
        )

        active = order_collection.find_one(
            {
                **q_base,
                "status": {"$in": ["Accepted", "Reached Restaurant", "Picked Up", "Out for Delivery"]},
            }
        )
        if active:
            aid = str(active["_id"])
            active["_id"] = aid
            active["id"] = aid
            active["order_id"] = aid
            active_order = active


    return {
        "partner": {
            "full_name": partner.get("full_name", ""),
            "is_online": partner.get("is_online", False),
            "rating": partner.get("rating", 0),
            "vehicle_type": partner.get("vehicle_type", ""),
            "total_deliveries": partner.get("total_deliveries", 0),
            "profile_photo": partner.get("profile_photo", ""),
            "profile_photo_url": partner.get("profile_photo_url", ""),
        },
        "today_deliveries": today_deliveries,
        "today_earnings": round(today_earnings, 2),
        "pending_pickups": pending_pickups,
        "active_order": active_order,
    }


@router.patch("/status")
def toggle_delivery_status(partner=Depends(get_current_delivery_partner)):
    partner_id = partner["_id"]

    try:
        oid = ObjectId(partner_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid partner ID.")

    doc = delivery_partner_collection.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Partner not found.")

    new_status = not doc.get("is_online", False)

    delivery_partner_collection.update_one(
        {"_id": oid},
        {"$set": {"is_online": new_status}},
    )

    return {
        "success": True,
        "message": "You are now Online" if new_status else "You are now Offline",
        "is_online": new_status,
    }


@router.get("/earnings")
def get_delivery_earnings(partner=Depends(get_current_delivery_partner)):
    partner_id = partner["_id"]

    today = datetime.now(timezone.utc).date()
    week_start = today - timedelta(days=today.weekday())

    all_delivered = []
    if order_collection is not None:
        all_delivered = list(
            order_collection.find(
                {
                    "delivery_partner_id": partner_id,
                    "status": "Delivered",
                }
            ).sort("delivered_at", -1)
        )

    today_earnings = 0.0
    week_earnings = 0.0
    total_earnings = 0.0
    history = []

    for o in all_delivered:
        earning = float(o.get("delivery_fee") or o.get("partner_earning") or 40.0)
        total_earnings += earning

        delivered_str = o.get("delivered_at") or o.get("updated_at") or ""
        o_date = None
        if delivered_str:
            try:
                if isinstance(delivered_str, datetime):
                    o_date = delivered_str.date()
                else:
                    o_date = datetime.fromisoformat(str(delivered_str).replace("Z", "+00:00")).date()
            except Exception:
                pass

        if o_date == today:
            today_earnings += earning
        if o_date and o_date >= week_start:
            week_earnings += earning

        history.append({
            "order_id": str(o["_id"]),
            "restaurant_name": o.get("restaurant_name", "Restaurant"),
            "customer_name": o.get("customer_name", "Customer"),
            "delivery_fee": round(earning, 2),
            "delivered_at": str(delivered_str),
        })

    return {
        "today_earnings": round(today_earnings, 2),
        "week_earnings": round(week_earnings, 2),
        "total_earnings": round(total_earnings, 2),
        "total_deliveries": len(all_delivered),
        "history": history,
    }
