from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, status

from app.models.user_model import user_collection
from app.schemas.user_schema import UpdateProfile, ChangePassword
from app.utils.security import verify_password, hash_password

router = APIRouter(tags=["Users"])


@router.get("/users/{user_id}")
def get_user(user_id: str):
    try:
        obj_id = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID.",
        )

    user = user_collection.find_one({"_id": obj_id})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return {
        "id": str(user["_id"]),
        "full_name": user["full_name"],
        "email": user["email"],
        "phone": user["phone"],
        "created_at": user.get("created_at"),
        "last_login": user.get("last_login"),
    }


@router.get("/users/profile/{user_id}")
def get_profile(user_id: str):
    return get_user(user_id)


@router.put("/users/profile/{user_id}")
def update_profile(user_id: str, profile: UpdateProfile):
    try:
        obj_id = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID.",
        )

    user = user_collection.find_one({"_id": obj_id})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    user_collection.update_one(
        {"_id": obj_id},
        {
            "$set": {
                "full_name": profile.full_name.strip(),
                "phone": profile.phone.strip(),
            }
        },
    )

    return {
        "success": True,
        "message": "Profile updated successfully.",
    }


@router.put("/users/change-password/{user_id}")
def change_password(user_id: str, data: ChangePassword):
    try:
        obj_id = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID.",
        )

    user = user_collection.find_one({"_id": obj_id})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if not verify_password(data.current_password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if data.new_password != data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match.",
        )

    user_collection.update_one(
        {"_id": obj_id},
        {
            "$set": {
                "password": hash_password(data.new_password),
            }
        },
    )

    return {
        "success": True,
        "message": "Password changed successfully.",
    }