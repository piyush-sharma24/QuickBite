from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status

from app.models.user_model import user_collection
from app.schemas.auth_schema import UserRegister, UserLogin
from app.utils.jwt_handle import create_access_token
from app.utils.security import hash_password, verify_password


router = APIRouter(
    prefix="/auth",
    tags=["User Authentication"],
)


@router.post("/register")
def register_user(user: UserRegister):
    """
    Register a new user.
    """

    email = user.email.lower().strip()
    phone = user.phone.strip()

    existing_email = user_collection.find_one({"email": email})
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered.",
        )

    existing_phone = user_collection.find_one({"phone": phone})
    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number is already registered.",
        )

    user_data = {
        "full_name": user.full_name.strip(),
        "email": email,
        "phone": phone,
        "password": hash_password(user.password),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_login": None,
    }

    result = user_collection.insert_one(user_data)

    user_id = str(result.inserted_id)

    access_token = create_access_token(
        {
            "sub": user_id,
            "email": email,
            "full_name": user_data["full_name"],
        }
    )

    return {
        "success": True,
        "message": "Registration successful.",
        "user_id": user_id,
        "full_name": user_data["full_name"],
        "email": email,
        "phone": phone,
        "access_token": access_token,
        "token_type": "Bearer",
    }


@router.post("/login")
def login_user(credentials: UserLogin):
    """
    Authenticate a user and return a JWT token.
    """

    email = credentials.email.lower().strip()

    user = user_collection.find_one({"email": email})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    if not verify_password(credentials.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    user_collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "last_login": datetime.now(timezone.utc).isoformat()
            }
        },
    )

    access_token = create_access_token(
        {
            "sub": str(user["_id"]),
            "email": user["email"],
            "full_name": user["full_name"],
        }
    )

    return {
        "success": True,
        "message": "Login successful.",
        "user_id": str(user["_id"]),
        "full_name": user["full_name"],
        "email": user["email"],
        "phone": user["phone"],
        "access_token": access_token,
        "token_type": "Bearer",
    }