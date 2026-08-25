from fastapi import APIRouter, HTTPException, status
from bson import ObjectId
from datetime import datetime

from app.models.offer_model import offer_collection
from app.models.restaurant_model import restaurant_collection
from app.schemas.offer_schema import OfferCreate, OfferUpdate

router = APIRouter(tags=["Restaurant Offers"])


@router.post("/restaurant/offers")
def create_offer(offer: OfferCreate):
    """
    Creates a new promotional offer for a restaurant.
    """
    try:
        rest = restaurant_collection.find_one({"_id": ObjectId(offer.restaurant_id)})
        if not rest:
            raise HTTPException(status_code=404, detail="Restaurant Not Found")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid Restaurant ID format")

    doc = offer.model_dump()
    doc["created_at"] = datetime.utcnow()
    doc["usage_count"] = 0
    doc["total_discount_given"] = 0.0
    doc["total_revenue_generated"] = 0.0

    res = offer_collection.insert_one(doc)
    doc["id"] = str(res.inserted_id)
    doc["_id"] = str(res.inserted_id)
    return {
        "success": True,
        "message": "Offer created successfully!",
        "offer": doc
    }


@router.get("/restaurant/offers/{restaurant_id}")
def get_restaurant_offers(restaurant_id: str):
    """
    Fetches all offers for a specific restaurant.
    """
    offers = list(offer_collection.find({"restaurant_id": restaurant_id}))
    for o in offers:
        o["id"] = str(o["_id"])
        o["_id"] = str(o["_id"])
    return offers


@router.get("/restaurants/offers/active")
def get_active_offers_summary():
    """
    Fetches active offers mapping for all restaurants to render badges on customer cards.
    """
    offers = list(offer_collection.find({"is_active": True}))
    summary = {}
    for o in offers:
        r_id = o.get("restaurant_id")
        if r_id:
            if r_id not in summary:
                summary[r_id] = []
            o["id"] = str(o["_id"])
            o["_id"] = str(o["_id"])
            summary[r_id].append(o)
    return summary


@router.patch("/restaurant/offers/{offer_id}/toggle")
def toggle_offer_status(offer_id: str):
    """
    Toggles an offer between active and inactive.
    """
    try:
        offer = offer_collection.find_one({"_id": ObjectId(offer_id)})
        if not offer:
            raise HTTPException(status_code=404, detail="Offer Not Found")

        new_status = not offer.get("is_active", True)
        offer_collection.update_one(
            {"_id": ObjectId(offer_id)},
            {"$set": {"is_active": new_status}}
        )

        return {
            "success": True,
            "message": f"Offer is now {'Active' if new_status else 'Inactive'}",
            "is_active": new_status
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail="Invalid Offer ID")


@router.delete("/restaurant/offers/{offer_id}")
def delete_offer(offer_id: str):
    """
    Deletes a restaurant offer.
    """
    try:
        res = offer_collection.delete_one({"_id": ObjectId(offer_id)})
        if res.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Offer Not Found")
        return {"success": True, "message": "Offer deleted successfully!"}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail="Invalid Offer ID")
