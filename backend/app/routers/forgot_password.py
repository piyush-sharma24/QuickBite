from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status

from app.models.user_model import user_collection
from app.schemas.auth_schema import ForgotPassword
from app.utils.security import hash_password

router = APIRouter(
    prefix="/auth",
    tags=["Forgot Password"],
)


@router.post("/forgot-password")
def forgot_password(data: ForgotPassword):
    """
    Reset user password using registered email.
    """

    user = user_collection.find_one(
        {"email": data.email.lower().strip()}
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    hashed_password = hash_password(data.new_password)

    user_collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "password": hashed_password,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        },
    )

    return {
        "success": True,
        "message": "Password updated successfully. You can now log in.",
    }