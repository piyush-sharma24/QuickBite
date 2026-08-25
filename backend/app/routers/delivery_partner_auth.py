from datetime import datetime, timezone
from fastapi import UploadFile, File, Form
import os
import shutil
import uuid
import bcrypt
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.models.delivery_partner_model import delivery_partner_collection
from app.schemas.delivery_partner_schema import (
    DeliveryPartnerRegister,
    DeliveryPartnerLogin,
    DeliveryPartnerApproval,
)
from app.utils.jwt_handle import create_access_token
from app.utils.delivery_auth import get_current_delivery_partner


router = APIRouter(prefix="/delivery", tags=["Delivery Partner Auth"])


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


@router.post("/register")
async def register_delivery_partner(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    vehicle_type: str = Form(...),
    vehicle_number: str = Form(...),
    license_photo: UploadFile = File(...),
    profile_photo: UploadFile = File(...),
):
    email = email.lower().strip()

    if delivery_partner_collection.find_one({"email": email}):
        raise HTTPException(
            status_code=400,
            detail="Email already registered."
        )

    os.makedirs("uploads/delivery_partners/profile", exist_ok=True)
    os.makedirs("uploads/delivery_partners/license", exist_ok=True)

    profile_filename = f"{uuid.uuid4()}_{profile_photo.filename}"
    license_filename = f"{uuid.uuid4()}_{license_photo.filename}"

    profile_path = os.path.join(
        "uploads",
        "delivery_partners",
        "profile",
        profile_filename,
    )

    license_path = os.path.join(
        "uploads",
        "delivery_partners",
        "license",
        license_filename,
    )

    with open(profile_path, "wb") as buffer:
        shutil.copyfileobj(profile_photo.file, buffer)

    with open(license_path, "wb") as buffer:
        shutil.copyfileobj(license_photo.file, buffer)

    doc = {
        "full_name": full_name.strip(),
        "email": email,
        "phone": phone.strip(),
        "password": hash_password(password),

        "vehicle_type": vehicle_type.strip(),
        "vehicle_number": vehicle_number.strip().upper(),

        "license_photo": license_path.replace("\\", "/"),
        "profile_photo": profile_path.replace("\\", "/"),

        "approval_status": "pending",
        "approval_note": "",

        "is_online": False,

        "rating": 0,
        "total_deliveries": 0,

        "created_at": datetime.now(timezone.utc).isoformat(),
        "approved_at": None,
    }

    result = delivery_partner_collection.insert_one(doc)

    return {
        "success": True,
        "message": "Registration submitted successfully. Please wait for admin approval.",
        "partner_id": str(result.inserted_id),
        "approval_status": "pending",
        "profile_photo": doc["profile_photo"],
        "license_photo": doc["license_photo"],
    }

@router.post("/login")
def login_delivery_partner(data: DeliveryPartnerLogin):
    partner = delivery_partner_collection.find_one(
        {"email": data.email.lower().strip()}
    )

    if not partner or not verify_password(data.password, partner.get("password", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    status = partner.get("approval_status", "pending")

    if status == "pending":
        raise HTTPException(
            status_code=403,
            detail="Your account is pending admin approval. Please wait.",
        )

    if status == "rejected":
        note = partner.get("approval_note") or "Contact support for details."
        raise HTTPException(
            status_code=403,
            detail=f"Your registration was rejected. {note}",
        )

    token = create_access_token(
        {
            "sub": str(partner["_id"]),
            "email": partner["email"],
            "role": "delivery_partner",
        }
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "partner_id": str(partner["_id"]),
        "full_name": partner.get("full_name", ""),
        "email": partner.get("email", ""),
        "profile_photo": partner.get("profile_photo", ""),
        "profile_photo_url": partner.get("profile_photo_url", ""),
        "approval_status": "approved",
    }


@router.get("/profile")
def get_delivery_profile(partner=Depends(get_current_delivery_partner)):
    partner["_id"] = str(partner["_id"])
    if "password" in partner:
        del partner["password"]
    return {"success": True, "partner": partner}


@router.put("/profile")
def update_delivery_profile(payload: dict, partner=Depends(get_current_delivery_partner)):
    partner_id = partner["_id"]

    try:
        oid = ObjectId(partner_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid partner ID.")

    update_fields = {}
    if "full_name" in payload and payload["full_name"].strip():
        update_fields["full_name"] = payload["full_name"].strip()
    if "phone" in payload and payload["phone"].strip():
        update_fields["phone"] = payload["phone"].strip()
    if "vehicle_type" in payload and payload["vehicle_type"].strip():
        update_fields["vehicle_type"] = payload["vehicle_type"].strip()
    if "vehicle_number" in payload and payload["vehicle_number"].strip():
        update_fields["vehicle_number"] = payload["vehicle_number"].strip().upper()

    if update_fields:
        delivery_partner_collection.update_one({"_id": oid}, {"$set": update_fields})

    updated_partner = delivery_partner_collection.find_one({"_id": oid})
    if updated_partner:
        updated_partner["_id"] = str(updated_partner["_id"])
        if "password" in updated_partner:
            del updated_partner["password"]

    return {"success": True, "message": "Profile updated successfully.", "partner": updated_partner}


@router.post("/forgot-password")
def forgot_password_delivery_partner(payload: dict):
    email = str(payload.get("email", "")).lower().strip()
    new_password = str(payload.get("new_password", "")).strip()

    if not email or not new_password:
        raise HTTPException(status_code=400, detail="Email and new password are required.")

    partner = delivery_partner_collection.find_one({"email": email})
    if not partner:
        raise HTTPException(status_code=404, detail="Delivery partner account with this email not found.")

    hashed = hash_password(new_password)
    delivery_partner_collection.update_one({"email": email}, {"$set": {"password": hashed}})

    return {"success": True, "message": "Password updated successfully. Please log in with your new password."}
