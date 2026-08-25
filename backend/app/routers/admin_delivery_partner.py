from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

from app.models.delivery_partner_model import delivery_partner_collection
from app.schemas.delivery_partner_schema import DeliveryPartnerApproval
from app.utils.admin_auth import get_current_admin

router = APIRouter(
    prefix="/admin/delivery-partners",
    tags=["Admin - Delivery Partners"],
)


@router.get("")
def get_all_delivery_partners(
    status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    query = {}
    if status in ("pending", "approved", "rejected"):
        query["approval_status"] = status

    partners = []
    for partner in delivery_partner_collection.find(query).sort("created_at", -1):
        partners.append({
            "partner_id": str(partner["_id"]),
            "full_name": partner.get("full_name"),
            "email": partner.get("email"),
            "phone": partner.get("phone"),
            "vehicle_type": partner.get("vehicle_type"),
            "vehicle_number": partner.get("vehicle_number"),
            "profile_photo": partner.get("profile_photo"),
            "license_photo": partner.get("license_photo"),
            "approval_status": partner.get("approval_status", "pending"),
            "created_at": partner.get("created_at"),
        })

    return {"success": True, "total": len(partners), "partners": partners}


@router.get("/{partner_id}")
def get_delivery_partner(partner_id: str, admin=Depends(get_current_admin)):
    if not ObjectId.is_valid(partner_id):
        raise HTTPException(status_code=400, detail="Invalid partner id.")

    partner = delivery_partner_collection.find_one({"_id": ObjectId(partner_id)})
    if not partner:
        raise HTTPException(status_code=404, detail="Delivery partner not found.")

    partner["_id"] = str(partner["_id"])
    partner.pop("password", None)

    return {"success": True, "partner": partner}


@router.patch("/{partner_id}/approval")
def approve_delivery_partner(
    partner_id: str,
    data: DeliveryPartnerApproval,
    admin=Depends(get_current_admin),
):
    if not ObjectId.is_valid(partner_id):
        raise HTTPException(status_code=400, detail="Invalid partner id.")

    partner = delivery_partner_collection.find_one({"_id": ObjectId(partner_id)})
    if not partner:
        raise HTTPException(status_code=404, detail="Delivery partner not found.")

    if data.status not in ("approved", "rejected"):
        raise HTTPException(
            status_code=400,
            detail="Status must be either 'approved' or 'rejected'.",
        )

    update_data = {
        "approval_status": data.status,
        "approval_note": getattr(data, "note", None) or "",
        "is_online": False,
    }
    if data.status == "approved":
        update_data["approved_at"] = datetime.now(timezone.utc).isoformat()
    else:
        update_data["approved_at"] = None

    delivery_partner_collection.update_one(
        {"_id": ObjectId(partner_id)},
        {"$set": update_data},
    )

    return {
        "success": True,
        "message": f"Delivery partner {data.status} successfully.",
    }

@router.delete("/{partner_id}")
def delete_delivery_partner(
    partner_id: str,
    admin=Depends(get_current_admin),
):
    if not ObjectId.is_valid(partner_id):
        raise HTTPException(status_code=400, detail="Invalid partner id.")

    result = delivery_partner_collection.delete_one({"_id": ObjectId(partner_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Partner not found.")

    return {"success": True, "message": "Delivery partner removed."}