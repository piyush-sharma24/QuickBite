from fastapi import APIRouter
from bson import ObjectId
from app.models.user_model import user_collection
from app.models.restaurant_model import restaurant_collection
from app.models.restaurant_owner_model import restaurant_owner_collection
from app.models.menu_model import menu_collection
from app.models.order_model import order_collection
from fastapi import Query, HTTPException, Depends
from app.utils.admin_auth import get_current_admin



router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


@router.get("/dashboard")
def dashboard( admin=Depends(get_current_admin)):
  

    total_users = user_collection.count_documents({})

    total_restaurants = restaurant_collection.count_documents({})

    total_menu_items = menu_collection.count_documents({})

    total_orders = order_collection.count_documents({})

    pending_orders = order_collection.count_documents({
        "status": "Pending"
    })

    preparing_orders = order_collection.count_documents({
        "status": "Preparing"
    })

    delivered_orders = order_collection.count_documents({
        "status": "Delivered"
    })

    cancelled_orders = order_collection.count_documents({
        "status": "Cancelled"
    })

    revenue = 0

    for order in order_collection.find():

        revenue += order["total_amount"]

    return {
        "total_users": total_users,
        "total_restaurants": total_restaurants,
        "total_menu_items": total_menu_items,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "preparing_orders": preparing_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "total_revenue": revenue
    }


@router.get("/latest-orders")
def latest_orders(admin=Depends(get_current_admin)):

    orders = list(
        order_collection.find().sort("created_at", -1).limit(10)
    )

    for order in orders:
        order["_id"] = str(order["_id"])

    return orders


@router.get("/recent-users")
def recent_users(admin=Depends(get_current_admin)):

    users = list(
        user_collection.find().sort("created_at", -1).limit(10)
    )

    for user in users:
        user["_id"] = str(user["_id"])
        user.pop("password", None)

    return users



@router.get("/order-status")
def order_status(admin=Depends(get_current_admin)):

    return {
        "pending": order_collection.count_documents(
            {"status": "Pending"}
        ),
        "preparing": order_collection.count_documents(
            {"status": "Preparing"}
        ),
        "delivered": order_collection.count_documents(
            {"status": "Delivered"}
        ),
        "cancelled": order_collection.count_documents(
            {"status": "Cancelled"}
        )
    }


@router.get("/revenue")
def revenue(admin=Depends(get_current_admin)):

    total = 0

    for order in order_collection.find():
        total += order.get("total_amount", 0)

    return {
        "total_revenue": total
    }


@router.get("/top-foods")
def top_foods(admin=Depends(get_current_admin)):

    foods = {}

    for order in order_collection.find():

        for item in order["items"]:

            name = item["food_name"]

            if name not in foods:
                foods[name] = 0

            foods[name] += item["quantity"]

    result = []

    for name, quantity in foods.items():

        result.append({
            "food_name": name,
            "sold": quantity
        })

    result.sort(
        key=lambda x: x["sold"],
        reverse=True
    )

    return result




@router.get("/top-restaurants")
def top_restaurants(admin=Depends(get_current_admin)):

    restaurants = {}

    for order in order_collection.find():

        for item in order["items"]:

            name = item["restaurant_name"]

            if name not in restaurants:
                restaurants[name] = {
                    "restaurant_name": name,
                    "orders": 0,
                    "revenue": 0
                }

            restaurants[name]["orders"] += item["quantity"]
            restaurants[name]["revenue"] += (
                item["price"] * item["quantity"]
            )

    result = list(restaurants.values())

    result.sort(
        key=lambda x: x["revenue"],
        reverse=True
    )

    return result


@router.get("/monthly-revenue")
def monthly_revenue(admin=Depends(get_current_admin)):

    monthly_data = {}

    for order in order_collection.find():

        month = order["created_at"][:7]  

        if month not in monthly_data:
            monthly_data[month] = 0

        monthly_data[month] += order["total_amount"]

    result = []

    for month, revenue in monthly_data.items():
        result.append({
            "month": month,
            "revenue": revenue
        })

    return result


@router.get("/monthly-orders")
def monthly_orders(admin=Depends(get_current_admin)):

    monthly = {}

    for order in order_collection.find():

        month = order["created_at"][:7]

        if month not in monthly:
            monthly[month] = 0

        monthly[month] += 1

    result = []

    for month, total in monthly.items():
        result.append({
            "month": month,
            "orders": total
        })

    return result

@router.get("/top-categories")
def top_categories(admin=Depends(get_current_admin)):

    categories = {}

    for order in order_collection.find():

        for item in order["items"]:

            category = item["category"]

            categories[category] = categories.get(category, 0) + item["quantity"]

    result = []

    for category, sold in categories.items():
        result.append({
            "category": category,
            "sold": sold
        })

    return result




@router.get("/all-orders")
def all_orders(status: str = Query(None), admin=Depends(get_current_admin)):

    query = {}

    if status:
        query["status"] = status

    orders = list(
        order_collection.find(query).sort("created_at", -1)
    )

    for order in orders:
        order["id"] = str(order["_id"])
        del order["_id"]

    return orders


@router.get("/all-users")
def all_users(admin=Depends(get_current_admin)):

    users = list(user_collection.find())

    for user in users:
        user["id"] = str(user["_id"])
        del user["_id"]

    return users

@router.get("/user-details/{user_id}")
def user_details(user_id: str,
                 admin=Depends(get_current_admin)):

    user = user_collection.find_one(
        {"_id": ObjectId(user_id)}
    )

    if not user:
        return {
            "message": "User Not Found"
        }

    user["id"] = str(user["_id"])
    del user["_id"]

    orders = list(
        order_collection.find(
            {"user_id": user_id}
        )
    )

    total_orders = len(orders)

    total_spent = 0
    pending = 0
    delivered = 0
    cancelled = 0

    for order in orders:

      
        order["id"] = str(order["_id"])
        del order["_id"]

        total_spent += order["total_amount"]

        if order["status"] == "Pending":
            pending += 1

        elif order["status"] == "Delivered":
            delivered += 1

        elif order["status"] == "Cancelled":
            cancelled += 1

    return {

        "user": user,

        "orders": orders,

        "total_orders": total_orders,

        "total_spent": total_spent,

        "pending": pending,

        "delivered": delivered,

        "cancelled": cancelled

    }

@router.get("/recent-logins")
def recent_logins(
    admin=Depends(get_current_admin)
):

    users = list(
        user_collection.find(
            {
                "last_login": {
                    "$ne": None
                }
            }
        ).sort("last_login", -1).limit(10)
    )

    result = []

    for user in users:

        result.append({
            "_id": str(user["_id"]),
            "full_name": user["full_name"],
            "email": user["email"],
            "last_login": user["last_login"]
        })

    return result


@router.get("/restaurants/pending")
def pending_restaurants(admin=Depends(get_current_admin)):
    restaurants = list(restaurant_collection.find({"approval_status": "pending"}))
    for r in restaurants:
        r["_id"] = str(r["_id"])
    return restaurants


@router.patch("/restaurants/{restaurant_id}/approve")
def approve_restaurant(restaurant_id: str, admin=Depends(get_current_admin)):
    try:
        oid = ObjectId(restaurant_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid restaurant ID.")

    result = restaurant_collection.update_one(
        {"_id": oid},
        {"$set": {"approval_status": "approved", "is_open": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Restaurant not found.")

    restaurant_owner_collection.update_one(
        {"restaurant_id": restaurant_id},
        {"$set": {"approval_status": "approved"}}
    )

    return {"success": True, "message": "Restaurant approved successfully."}


@router.patch("/restaurants/{restaurant_id}/reject")
def reject_restaurant(restaurant_id: str, admin=Depends(get_current_admin)):
    try:
        oid = ObjectId(restaurant_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid restaurant ID.")

    result = restaurant_collection.update_one(
        {"_id": oid},
        {"$set": {"approval_status": "rejected", "is_open": False}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Restaurant not found.")

    restaurant_owner_collection.update_one(
        {"restaurant_id": restaurant_id},
        {"$set": {"approval_status": "rejected"}}
    )

    return {"success": True, "message": "Restaurant application rejected."}


