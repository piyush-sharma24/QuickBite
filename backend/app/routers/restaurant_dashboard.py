from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from pydantic import BaseModel
from app.utils.restaurant_auth import get_current_restaurant

from app.models.restaurant_model import restaurant_collection
from app.models.menu_model import menu_collection
from app.models.order_model import order_collection
from app.models.review_model import review_collection
from app.schemas.restaurant_schema import RestaurantUpdate, RestaurantSettings

router = APIRouter(
    prefix="/restaurant",
    tags=["Restaurant Dashboard"]
)


class StatusToggleRequest(BaseModel):
    is_open: bool | None = None


# @router.post("/dashboard/status/")
@router.patch("/status")
def toggle_restaurant_status(
    payload: StatusToggleRequest = None,
    owner=Depends(get_current_restaurant)
):
    """
    Toggles the operational status (is_open) of the restaurant.
    """
    restaurant_id = owner["restaurant_id"]

    try:
        restaurant_object_id = ObjectId(restaurant_id)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid restaurant ID format."
        )

    restaurant = restaurant_collection.find_one({"_id": restaurant_object_id})
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found.")

    # Explicit payload choice or toggle current state
    if payload and payload.is_open is not None:
        new_status = payload.is_open
    else:
        new_status = not restaurant.get("is_open", True)

    restaurant_collection.update_one(
        {"_id": restaurant_object_id},
        {"$set": {"is_open": new_status}}
    )

    msg = "Restaurant Opened Successfully" if new_status else "Restaurant Closed Successfully"

    return {
        "success": True,
        "message": msg,
        "is_open": new_status
    }


@router.get("/dashboard")
def dashboard(owner=Depends(get_current_restaurant)):

    restaurant_id = owner["restaurant_id"]

    try:
        restaurant_object_id = ObjectId(restaurant_id)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid restaurant ID format."
        )

    restaurant = restaurant_collection.find_one(
        {"_id": restaurant_object_id}
    )

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found."
        )

    restaurant["_id"] = str(restaurant["_id"])

    total_menu = menu_collection.count_documents(
        {"restaurant_id": restaurant_id}
    )

    total_orders = order_collection.count_documents(
        {"restaurant_id": restaurant_id}
    )

    pending_orders = order_collection.count_documents(
        {
            "restaurant_id": restaurant_id,
            "status": "Pending"
        }
    )

    preparing_orders = order_collection.count_documents(
        {
            "restaurant_id": restaurant_id,
            "status": "Preparing"
        }
    )

    delivered_orders = order_collection.count_documents(
        {
            "restaurant_id": restaurant_id,
            "status": "Delivered"
        }
    )

    cancelled_orders = order_collection.count_documents(
        {
            "restaurant_id": restaurant_id,
            "status": "Cancelled"
        }
    )

    revenue = 0
    today_revenue = 0
    month_revenue = 0

    today = datetime.now(timezone.utc).date()
    current_month = today.month
    current_year = today.year

    # Daily Revenue Setup (Last 7 Days)
    last_7_days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    last_7_days_set = set(last_7_days)
    daily_revenue_map = {day.strftime("%a"): 0 for day in last_7_days}

    # Food count map for top selling foods
    food_counts = {}

    orders = list(
        order_collection.find(
            {"restaurant_id": restaurant_id}
        ).sort("created_at", -1)
    )

    for order in orders:

        amount = order.get("total_amount", 0)
        revenue += amount

        try:
            created_at_val = order.get("created_at")
            if isinstance(created_at_val, datetime):
                order_date = created_at_val
            else:
                order_date = datetime.fromisoformat(str(created_at_val))

            if order_date.date() == today:
                today_revenue += amount

            if (
                order_date.month == current_month
                and
                order_date.year == current_year
            ):
                month_revenue += amount

            if order_date.date() in last_7_days_set:
                day_str = order_date.strftime("%a")
                if day_str in daily_revenue_map:
                    daily_revenue_map[day_str] += amount

        except Exception:
            pass

        items = order.get("items", [])
        for item in items:
            food_name = item.get("food_name") or item.get("name") or "Unknown"
            quantity = item.get("quantity", 1)
            food_counts[food_name] = food_counts.get(food_name, 0) + quantity

        order["_id"] = str(order["_id"])

    revenue_chart = [
        {"day": day_str, "amount": amount}
        for day_str, amount in daily_revenue_map.items()
    ]

    order_chart = [
        {"status": "Pending", "count": pending_orders},
        {"status": "Preparing", "count": preparing_orders},
        {"status": "Delivered", "count": delivered_orders},
        {"status": "Cancelled", "count": cancelled_orders}
    ]

    top_foods = [
        {
            "food_name": food_name,
            "orders": count
        }
        for food_name, count in sorted(
            food_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
    ]

    reviews = list(
        review_collection.find(
            {"restaurant_id": restaurant_id}
        ).sort("created_at", -1)
    )

    total_reviews = len(reviews)
    average_rating = 0

    if total_reviews:
        average_rating = round(
            sum(
                review.get("rating", 0)
                for review in reviews
            ) / total_reviews,
            1
        )

    for review in reviews:
        review["_id"] = str(review["_id"])

    return {
        "restaurant": {
            "restaurant_name": restaurant.get("restaurant_name", ""),
            "is_open": restaurant.get("is_open", True)
        },

        "total_menu": total_menu,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "preparing_orders": preparing_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,

        "revenue": revenue,
        "today_revenue": today_revenue,
        "month_revenue": month_revenue,

        "revenue_chart": revenue_chart,
        "order_chart": order_chart,
        "top_foods": top_foods,

        "total_reviews": total_reviews,
        "average_rating": average_rating,

        "recent_orders": orders[:5],
        "recent_reviews": reviews[:5]
    }


@router.get("/orders")
def get_restaurant_orders(owner=Depends(get_current_restaurant)):
    """
    List all orders for the logged-in restaurant owner.
    Django calls: GET /restaurant/orders  (with Bearer token)
    """
    restaurant_id = owner["restaurant_id"]

    orders = list(
        order_collection.find(
            {"restaurant_id": restaurant_id}
        ).sort("created_at", -1)
    )

    for order in orders:
        order["_id"] = str(order["_id"])
        if "user_id" in order and order["user_id"] is not None:
            order["user_id"] = str(order["user_id"])

    return orders


@router.get("/profile")
def profile(owner=Depends(get_current_restaurant)):

    try:
        restaurant_object_id = ObjectId(owner["restaurant_id"])
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid restaurant ID format."
        )

    restaurant = restaurant_collection.find_one(
        {"_id": restaurant_object_id}
    )

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found."
        )

    restaurant["_id"] = str(restaurant["_id"])

    return restaurant


@router.put("/profile")
def update_profile(
    data: RestaurantUpdate,
    owner=Depends(get_current_restaurant)
):

    restaurant_id = owner["restaurant_id"]

    try:
        restaurant_object_id = ObjectId(restaurant_id)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid restaurant ID format."
        )

    result = restaurant_collection.update_one(
        {"_id": restaurant_object_id},
        {
            "$set": {
                "restaurant_name": data.restaurant_name,
                "cuisine": data.cuisine,
                "phone": data.phone,
                "address": data.address,
                "opening_time": data.opening_time,
                "closing_time": data.closing_time,
                "image": data.image,
            }
        }
    )

    if result.modified_count == 0:
        raise HTTPException(
            status_code=400,
            detail="No changes made."
        )

    return {
        "message": "Profile updated successfully."
    }


# ============================================================
# RESTAURANT SETTINGS
# ============================================================

DEFAULT_SETTINGS = {
    "auto_accept_orders": False,
    "vacation_mode": False,
    "minimum_order_amount": 0,
    "preparation_time": 20,
    "delivery_radius": 5,
    "notify_new_order": True,
    "notify_order_ready": True,
    "notify_new_review": True,
}


@router.get("/settings")
def get_settings(owner=Depends(get_current_restaurant)):

    try:
        restaurant_object_id = ObjectId(owner["restaurant_id"])
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid restaurant ID format."
        )

    restaurant = restaurant_collection.find_one(
        {"_id": restaurant_object_id}
    )

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found."
        )

    settings = {**DEFAULT_SETTINGS, **restaurant.get("settings", {})}

    return settings


@router.put("/settings")
def update_settings(
    data: RestaurantSettings,
    owner=Depends(get_current_restaurant)
):

    try:
        restaurant_object_id = ObjectId(owner["restaurant_id"])
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid restaurant ID format."
        )

    result = restaurant_collection.update_one(
        {"_id": restaurant_object_id},
        {
            "$set": {
                "settings": data.model_dump()
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found."
        )

    return {
        "success": True,
        "message": "Settings updated successfully.",
        "settings": data.model_dump()
    }

@router.get("/analytics")
def restaurant_analytics(
    period: str = "30d",  # 7d | 30d | month
    owner=Depends(get_current_restaurant),
):
    restaurant_id = owner["restaurant_id"]
    now = datetime.now(timezone.utc)
    today = now.date()

    if period == "7d":
        start = datetime.combine(today - timedelta(days=6), datetime.min.time(), tzinfo=timezone.utc)
    elif period == "month":
        start = datetime(today.year, today.month, 1, tzinfo=timezone.utc)
    else:
        # default 30d
        period = "30d"
        start = datetime.combine(today - timedelta(days=29), datetime.min.time(), tzinfo=timezone.utc)

    orders = list(
        order_collection.find({"restaurant_id": restaurant_id}).sort("created_at", -1)
    )

    def parse_date(order):
        try:
            val = order.get("created_at")
            if isinstance(val, datetime):
                return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
            return datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        except Exception:
            return None

    filtered = []
    for o in orders:
        dt = parse_date(o)
        if dt and dt >= start:
            o["_parsed"] = dt
            filtered.append(o)

    total_orders = len(filtered)
    revenue = sum(o.get("total_amount", 0) or 0 for o in filtered)
    delivered = sum(1 for o in filtered if o.get("status") == "Delivered")
    cancelled = sum(1 for o in filtered if o.get("status") == "Cancelled")
    aov = round(revenue / total_orders, 2) if total_orders else 0
    cancel_rate = round((cancelled / total_orders) * 100, 1) if total_orders else 0

    # Daily revenue + order counts for chart
    day_count = 7 if period == "7d" else (today.day if period == "month" else 30)
    days = [(today - timedelta(days=i)) for i in range(day_count - 1, -1, -1)]
    revenue_by_day = {d.isoformat(): 0 for d in days}
    orders_by_day = {d.isoformat(): 0 for d in days}

    hour_counts = {h: 0 for h in range(24)}
    food_counts = {}
    category_counts = {}

    for o in filtered:
        dt = o["_parsed"]
        dkey = dt.date().isoformat()
        if dkey in revenue_by_day:
            revenue_by_day[dkey] += o.get("total_amount", 0) or 0
            orders_by_day[dkey] += 1
        hour_counts[dt.hour] = hour_counts.get(dt.hour, 0) + 1

        for item in o.get("items", []):
            name = item.get("food_name") or item.get("name") or "Unknown"
            cat = item.get("category") or "Other"
            qty = item.get("quantity", 1) or 1
            food_counts[name] = food_counts.get(name, 0) + qty
            category_counts[cat] = category_counts.get(cat, 0) + qty

    peak_hour = max(hour_counts, key=hour_counts.get) if any(hour_counts.values()) else None

    revenue_trend = [
        {"date": k, "label": datetime.fromisoformat(k).strftime("%d %b"), "amount": round(v, 2)}
        for k, v in revenue_by_day.items()
    ]
    orders_trend = [
        {"date": k, "label": datetime.fromisoformat(k).strftime("%d %b"), "count": v}
        for k, v in orders_by_day.items()
    ]
    top_foods = [
        {"food_name": n, "orders": c}
        for n, c in sorted(food_counts.items(), key=lambda x: x[1], reverse=True)[:8]
    ]
    category_sales = [
        {"category": c, "count": n}
        for c, n in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
    ]
    orders_by_hour = [{"hour": h, "count": hour_counts[h]} for h in range(24)]

    return {
        "period": period,
        "kpis": {
            "revenue": round(revenue, 2),
            "total_orders": total_orders,
            "delivered": delivered,
            "cancelled": cancelled,
            "average_order_value": aov,
            "cancel_rate": cancel_rate,
            "peak_hour": peak_hour,
        },
        "revenue_trend": revenue_trend,
        "orders_trend": orders_trend,
        "orders_by_hour": orders_by_hour,
        "top_foods": top_foods,
        "category_sales": category_sales,
    }


@router.get("/reviews")
def get_restaurant_reviews_list(owner=Depends(get_current_restaurant)):
    restaurant_id = owner["restaurant_id"]
    reviews = list(
        review_collection.find(
            {"restaurant_id": restaurant_id}
        ).sort("created_at", -1)
    )
    for review in reviews:
        review["_id"] = str(review["_id"])
    return reviews