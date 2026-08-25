from datetime import datetime, timezone
import os
import shutil
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Form, UploadFile, File

from bson import ObjectId

from app.models.restaurant_owner_model import restaurant_owner_collection
from app.models.restaurant_model import restaurant_collection
from app.schemas.restaurant_owner_schema import RestaurantOwnerLogin
from app.utils.security import hash_password, verify_password
from app.utils.jwt_handle import create_access_token

router = APIRouter(
    prefix="/restaurant",
    tags=["Restaurant Authentication"],
)


@router.post("/register")
async def register_restaurant_owner(
    restaurant_name: str = Form(...),
    owner_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    address: str = Form(""),
    cuisine: str = Form(""),
    opening_time: str = Form("10:00 AM"),
    closing_time: str = Form("11:00 PM"),
    fssai_license: str = Form(""),
    image: Optional[UploadFile] = File(None),
):
    email = email.lower().strip()

    existing_email = restaurant_owner_collection.find_one({"email": email})
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered.",
        )

    image_filename = "default_restaurant.jpg"
    if image and image.filename:
        os.makedirs("uploads/restaurants", exist_ok=True)
        unique_filename = f"{uuid.uuid4()}_{image.filename}"
        file_path = os.path.join("uploads", "restaurants", unique_filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        image_filename = file_path.replace("\\", "/")

    # Create Restaurant Entry in DB
    restaurant_doc = {
        "restaurant_name": restaurant_name.strip(),
        "owner_name": owner_name.strip(),
        "address": address.strip(),
        "cuisine": cuisine.strip(),
        "phone": phone.strip(),
        "opening_time": opening_time.strip(),
        "closing_time": closing_time.strip(),
        "fssai_license": fssai_license.strip(),
        "image": image_filename,
        "is_open": False,
        "approval_status": "pending",
        "rating": 0.0,
        "total_reviews": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    rest_result = restaurant_collection.insert_one(restaurant_doc)
    restaurant_id = str(rest_result.inserted_id)

    # Create Owner Entry in DB
    owner_data = {
        "restaurant_id": restaurant_id,
        "owner_name": owner_name.strip(),
        "email": email,
        "phone": phone.strip(),
        "password": hash_password(password),
        "approval_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    owner_result = restaurant_owner_collection.insert_one(owner_data)

    return {
        "success": True,
        "message": "Restaurant registered successfully! Please wait for admin approval.",
        "restaurant_id": restaurant_id,
        "owner_id": str(owner_result.inserted_id),
        "approval_status": "pending",
    }


@router.post("/login")
def login_restaurant_owner(credentials: RestaurantOwnerLogin):
    email = credentials.email.lower().strip()
    existing_owner = restaurant_owner_collection.find_one({"email": email})

    if not existing_owner or not verify_password(credentials.password, existing_owner["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    # Approval Status Check (Defaults to 'approved' for pre-existing legacy accounts)
    status_state = existing_owner.get("approval_status", "approved")
    if status_state == "pending":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your restaurant application is pending admin approval. Please wait for approval before logging in.",
        )
    elif status_state == "rejected":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your restaurant registration was rejected by admin. Please contact support.",
        )


    restaurant_owner_collection.update_one(
        {"_id": existing_owner["_id"]},
        {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}},
    )

    access_token = create_access_token(
        {
            "sub": str(existing_owner["_id"]),
            "restaurant_id": existing_owner["restaurant_id"],
            "email": existing_owner["email"],
            "role": "restaurant_owner",
        }
    )

    return {
        "success": True,
        "message": "Login successful.",
        "owner_id": str(existing_owner["_id"]),
        "restaurant_id": existing_owner["restaurant_id"],
        "owner_name": existing_owner.get("owner_name", ""),
        "access_token": access_token,
        "token_type": "Bearer",
    }