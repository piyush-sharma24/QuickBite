import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.models.order_model import order_collection
from app.models.restaurant_model import restaurant_collection
from app.models.review_model import review_collection

router = APIRouter(prefix="/review", tags=["Reviews"])

# Base directory for uploads
UPLOAD_DIR = Path("static") / "uploads" / "reviews"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def recalculate_restaurant_rating(restaurant_id: str) -> dict:
    """
    Recalculates the average rating and review count for a restaurant
    and updates the restaurant collection in MongoDB.
    """
    reviews = list(review_collection.find({"restaurant_id": restaurant_id}))
    total_reviews = len(reviews)

    if total_reviews == 0:
        avg_rating = 0.0
    else:
        avg_rating = round(sum(r.get("rating", 0) for r in reviews) / total_reviews, 1)

    try:
        restaurant_collection.update_one(
            {"_id": ObjectId(restaurant_id)},
            {"$set": {"rating": avg_rating, "total_reviews": total_reviews}}
        )
    except InvalidId:
        pass

    return {"average_rating": avg_rating, "total_reviews": total_reviews}


@router.post("/submit")
async def add_review(
    order_id: str = Form(...),
    user_id: str = Form(...),
    restaurant_id: str = Form(...),
    rating: int = Form(...),
    review: str = Form(...),
    photo: UploadFile = File(None),
):
    """
    Submits a review for a delivered order, handles optional photo upload,
    and updates restaurant rating totals.
    """
    try:
        order_obj_id = ObjectId(order_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid order ID format."
        )

    order = order_collection.find_one({"_id": order_obj_id})
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )

    if str(order.get("user_id")) != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="You cannot review this order."
        )

    if order.get("status") != "Delivered":
        return {"success": False, "message": "You can only review after delivery."}

    if review_collection.find_one({"order_id": order_id}):
        return {"success": False, "message": "Review already submitted for this order."}

    photo_url = None
    if photo and photo.filename:
        ext = photo.filename.split(".")[-1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = UPLOAD_DIR / filename

        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)

        # Force POSIX slashes for standard HTTP URL resolution
        photo_url = f"/{filepath.as_posix()}"

    review_data = {
    "order_id": order_id,
    "user_id": user_id,
    "restaurant_id": restaurant_id,

    "customer_name": order.get("customer_name"),
    "food_name": order.get("items", [{}])[0].get("food_name", ""),

    "rating": max(1, min(5, rating)),
    "review": review.strip(),
    "photo": photo_url,

    "created_at": datetime.now(timezone.utc).isoformat(),
}
    review_collection.insert_one(review_data)

    # Recalculate and update restaurant profile aggregations
    recalculate_restaurant_rating(restaurant_id)

    # Mark order as reviewed
    order_collection.update_one(
        {"_id": order_obj_id}, {"$set": {"reviewed": True}}
    )

    return {"success": True, "message": "Review submitted successfully."}


@router.get("/restaurant/{restaurant_id}")
async def get_restaurant_reviews(restaurant_id: str):
    """
    Returns all public reviews submitted for a specific restaurant.
    """
    reviews = list(review_collection.find({"restaurant_id": restaurant_id}))
    for r in reviews:
        r["_id"] = str(r["_id"])
    return reviews


@router.get("/restaurant/{restaurant_id}/summary")
async def get_restaurant_rating_summary(restaurant_id: str):
    """
    Aggregated rating and review count endpoint for search & browse views.
    """
    reviews = list(review_collection.find({"restaurant_id": restaurant_id}))
    total_reviews = len(reviews)

    if total_reviews == 0:
        return {
            "restaurant_id": restaurant_id,
            "average_rating": 0.0,
            "total_reviews": 0
        }

    avg_rating = round(sum(r.get("rating", 0) for r in reviews) / total_reviews, 1)
    return {
        "restaurant_id": restaurant_id,
        "average_rating": avg_rating,
        "total_reviews": total_reviews
    }


@router.get("/order/{order_id}")
async def get_review_by_order(order_id: str):
    """
    Retrieves review details for a specific order.
    """
    review = review_collection.find_one({"order_id": order_id})
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found."
        )

    review["_id"] = str(review["_id"])
    return review


@router.put("/edit/{review_id}")
async def edit_review(
    review_id: str,
    rating: int = Form(...),
    review: str = Form(...),
    photo: UploadFile = File(None),
):
    """
    Updates an existing review and updates the restaurant's rating totals.
    """
    try:
        rev_obj_id = ObjectId(review_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid review ID format."
        )

    existing = review_collection.find_one({"_id": rev_obj_id})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found."
        )

    update_data = {
        "rating": max(1, min(5, rating)),
        "review": review.strip(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    if photo and photo.filename:
        ext = photo.filename.split(".")[-1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = UPLOAD_DIR / filename

        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)

        update_data["photo"] = f"/{filepath.as_posix()}"

        # Clean up old photo file if it exists
        old_photo = existing.get("photo")
        if old_photo:
            old_file_path = Path(old_photo.lstrip("/"))
            if old_file_path.exists():
                try:
                    os.remove(old_file_path)
                except OSError:
                    pass

    review_collection.update_one({"_id": rev_obj_id}, {"$set": update_data})

    # Recalculate restaurant metrics after edit
    recalculate_restaurant_rating(existing["restaurant_id"])

    return {"success": True, "message": "Review updated successfully."}