from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status

from app.models.admin_model import admin_collection
from app.schemas.admin_schema import AdminLogin
from app.utils.jwt_handle import create_access_token
from app.utils.security import verify_password

router = APIRouter(
    prefix="/admin",
    tags=["Admin Authentication"]
)


@router.post("/login")
def login(admin: AdminLogin):
    """
    Authenticates admin credentials, updates last login timestamp,
    and returns a JWT bearer access token.
    """
    existing_admin = admin_collection.find_one({"username": admin.username})

    if not existing_admin or not verify_password(admin.password, existing_admin["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    last_login_time = datetime.now(timezone.utc).isoformat()

    admin_collection.update_one(
        {"_id": existing_admin["_id"]},
        {"$set": {"last_login": last_login_time}}
    )

    role = existing_admin.get("role", "admin")

    access_token = create_access_token(
        {
            "sub": str(existing_admin["_id"]),
            "username": existing_admin["username"],
            "role": role,
        }
    )

    return {
        "success": True,
        "message": "Login Successful",
        "username": existing_admin["username"],
        "role": role,
        "access_token": access_token,
        "token_type": "Bearer",
    }