from datetime import datetime, timezone
import re
from bson import ObjectId
from fastapi import APIRouter, HTTPException, status

from app.models.restaurant_model import restaurant_collection
from app.models.restaurant_owner_model import restaurant_owner_collection
from app.schemas.restaurant_schema import Restaurant, AdminRestaurantCreate
from app.utils.security import hash_password

router = APIRouter(tags=["Restaurants"])


@router.post("/restaurants")
def add_restaurant(payload: AdminRestaurantCreate):
    rest_data = payload.model_dump()

    owner_name = rest_data.pop("owner_name", None)
    email = rest_data.pop("email", None)
    password = rest_data.pop("password", None)
    phone = rest_data.get("phone", "9876543210")

    rest_name = rest_data.get("restaurant_name", "Restaurant").strip()

    # Generate default email/password if missing
    clean_slug = re.sub(r'[\s_-]+', '', re.sub(r'[^\w\s-]', '', rest_name.lower().strip())) or "restaurant"
    final_email = email.lower().strip() if email else f"{clean_slug}@quickbite.com"

    # Check duplicate email
    if restaurant_owner_collection.find_one({"email": final_email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{final_email}' is already registered to another owner."
        )

    # 1. Insert Restaurant Document
    rest_data["rating"] = 0.0
    rest_data["total_reviews"] = 0
    rest_data["is_open"] = True
    rest_data["approval_status"] = "approved"
    rest_data["created_at"] = datetime.now(timezone.utc).isoformat()

    rest_result = restaurant_collection.insert_one(rest_data)
    restaurant_id = str(rest_result.inserted_id)

    # 2. Insert Linked Owner Document with Rollback Protection
    try:
        final_password = password if password else f"{re.sub(r'[^a-zA-Z0-9]', '', rest_name.title())}@2026"
        final_owner_name = owner_name.strip() if owner_name else f"{rest_name} Owner"

        owner_doc = {
            "restaurant_id": restaurant_id,
            "owner_name": final_owner_name,
            "email": final_email,
            "phone": phone,
            "password": hash_password(final_password),
            "approval_status": "approved",
            "must_change_password": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        owner_res = restaurant_owner_collection.insert_one(owner_doc)
        owner_id = str(owner_res.inserted_id)

        # 3. Update Restaurant with Owner ID & Email
        restaurant_collection.update_one(
            {"_id": rest_result.inserted_id},
            {"$set": {"owner_id": owner_id, "owner_email": final_email}}
        )

        return {
            "success": True,
            "message": "Restaurant and Owner Account Created Successfully",
            "restaurant_id": restaurant_id,
            "owner_id": owner_id,
            "owner_email": final_email,
            "temporary_password": final_password,
        }
    except Exception as e:
        # Rollback restaurant doc to maintain atomic consistency
        restaurant_collection.delete_one({"_id": rest_result.inserted_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create owner account: {str(e)}"
        )









@router.get("/restaurants")
def get_restaurants():

    restaurants = list(restaurant_collection.find())

    for restaurant in restaurants:
        restaurant["_id"] = str(restaurant["_id"])

    return restaurants


@router.get("/restaurants/{restaurant_id}")
def get_restaurant(restaurant_id: str):

    restaurant = restaurant_collection.find_one(
        {"_id": ObjectId(restaurant_id)}
    )

    if not restaurant:
        return {
            "success": False,
            "message": "Restaurant Not Found"
        }

    restaurant["_id"] = str(restaurant["_id"])

    return restaurant


@router.put("/restaurants/{restaurant_id}")
def update_restaurant(
    restaurant_id: str,
    restaurant: Restaurant
):

    restaurant_data = restaurant.model_dump()

    result = restaurant_collection.update_one(
        {"_id": ObjectId(restaurant_id)},
        {
            "$set": {
                "restaurant_name": restaurant_data["restaurant_name"],
                "address": restaurant_data["address"],
                "cuisine": restaurant_data["cuisine"],
                "phone": restaurant_data["phone"],
                "opening_time": restaurant_data["opening_time"],
                "closing_time": restaurant_data["closing_time"],
                "image": restaurant_data["image"],
                "is_open": restaurant_data["is_open"],
            }
        }
    )

    if result.modified_count == 0:
        return {
            "success": False,
            "message": "No Restaurant Updated"
        }

    return {
        "success": True,
        "message": "Restaurant Updated Successfully"
    }


@router.patch("/restaurants/{restaurant_id}/status")
def toggle_restaurant_status(restaurant_id: str):

    restaurant = restaurant_collection.find_one(
        {"_id": ObjectId(restaurant_id)}
    )

    if not restaurant:
        return {
            "success": False,
            "message": "Restaurant Not Found"
        }

    new_status = not restaurant.get("is_open", True)

    restaurant_collection.update_one(
        {"_id": ObjectId(restaurant_id)},
        {
            "$set": {
                "is_open": new_status
            }
        }
    )

    return {
        "success": True,
        "message": (
            "Restaurant Opened Successfully"
            if new_status
            else
            "Restaurant Closed Successfully"
        ),
        "is_open": new_status
    }


@router.delete("/restaurants/{restaurant_id}")
def delete_restaurant(restaurant_id: str):

    result = restaurant_collection.delete_one(
        {"_id": ObjectId(restaurant_id)}
    )

    if result.deleted_count == 0:
        return {
            "success": False,
            "message": "Restaurant Not Found"
        }

    return {
        "success": True,
        "message": "Restaurant Deleted Successfully"
    }


