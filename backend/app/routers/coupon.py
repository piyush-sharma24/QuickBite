from fastapi import APIRouter, HTTPException, status
from bson import ObjectId
from datetime import datetime

from app.models.coupon_model import coupon_collection, coupon_usage_collection
from app.models.order_model import order_collection
from app.schemas.coupon_schema import CouponCreate, CouponApplyRequest

router = APIRouter(tags=["Admin Coupons"])


@router.post("/admin/coupons")
def create_coupon(coupon: CouponCreate):
    """
    Creates a new platform or restaurant-specific coupon code.
    """
    code = coupon.coupon_code.strip().upper()
    existing = coupon_collection.find_one({"coupon_code": code})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Coupon code '{code}' already exists."
        )

    doc = coupon.model_dump()
    doc["coupon_code"] = code
    doc["created_at"] = datetime.utcnow()
    doc["usage_count"] = 0
    doc["total_discount_given"] = 0.0
    doc["total_revenue_generated"] = 0.0

    res = coupon_collection.insert_one(doc)
    doc["id"] = str(res.inserted_id)
    doc["_id"] = str(res.inserted_id)
    return {
        "success": True,
        "message": f"Coupon '{code}' created successfully!",
        "coupon": doc
    }


@router.get("/admin/coupons")
def list_coupons():
    """
    Lists all platform and restaurant coupons.
    """
    coupons = list(coupon_collection.find())
    for c in coupons:
        c["id"] = str(c["_id"])
        c["_id"] = str(c["_id"])
    return coupons


@router.patch("/admin/coupons/{coupon_id}/toggle")
def toggle_coupon(coupon_id: str):
    """
    Enables or disables a coupon code.
    """
    try:
        c = coupon_collection.find_one({"_id": ObjectId(coupon_id)})
        if not c:
            raise HTTPException(status_code=404, detail="Coupon Not Found")

        new_status = not c.get("is_active", True)
        coupon_collection.update_one(
            {"_id": ObjectId(coupon_id)},
            {"$set": {"is_active": new_status}}
        )
        return {
            "success": True,
            "message": f"Coupon is now {'Active' if new_status else 'Inactive'}",
            "is_active": new_status
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail="Invalid Coupon ID")


@router.delete("/admin/coupons/{coupon_id}")
def delete_coupon(coupon_id: str):
    """
    Deletes a coupon code.
    """
    try:
        res = coupon_collection.delete_one({"_id": ObjectId(coupon_id)})
        if res.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Coupon Not Found")
        return {"success": True, "message": "Coupon deleted successfully!"}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail="Invalid Coupon ID")


@router.post("/checkout/validate-coupon")
def validate_coupon(req: CouponApplyRequest):
    """
    Validates a manual coupon code applied by customer at checkout.
    Checks expiry, minimum order amount, usage limits, and user limits.
    """
    code = req.coupon_code.strip().upper()
    c = coupon_collection.find_one({"coupon_code": code})

    if not c:
        raise HTTPException(status_code=404, detail=f"Coupon '{code}' is invalid.")

    if not c.get("is_active", True):
        raise HTTPException(status_code=400, detail=f"Coupon '{code}' is currently inactive.")

    if c.get("expiry_date"):
        exp = c["expiry_date"]
        if isinstance(exp, str):
            exp = datetime.fromisoformat(exp)
        if datetime.utcnow() > exp:
            raise HTTPException(status_code=400, detail=f"Coupon '{code}' has expired.")

    min_order = c.get("min_order_amount", 0.0)
    if req.subtotal < min_order:
        raise HTTPException(
            status_code=400,
            detail=f"Coupon '{code}' requires a minimum order amount of ₹{min_order}."
        )

    req_rest = c.get("restaurant_id")
    if req_rest and req.restaurant_id and str(req_rest) != str(req.restaurant_id):
        raise HTTPException(
            status_code=400,
            detail=f"Coupon '{code}' is not valid for this restaurant."
        )

    max_limit = c.get("max_usage_limit", 1000)
    if c.get("usage_count", 0) >= max_limit:
        raise HTTPException(status_code=400, detail=f"Coupon '{code}' usage limit has been reached.")

    per_user = c.get("per_user_limit", 1)
    user_usage = coupon_usage_collection.count_documents({"coupon_code": code, "user_id": req.user_id})
    if user_usage >= per_user:
        raise HTTPException(status_code=400, detail=f"You have already used coupon '{code}'.")

    if c.get("first_order_only", False):
        user_orders = order_collection.count_documents({"user_id": req.user_id})
        if user_orders > 0:
            raise HTTPException(status_code=400, detail=f"Coupon '{code}' is valid for first orders only.")

    disc_type = c.get("discount_type", "flat")
    disc_val = c.get("discount_value", 0.0)
    max_disc = c.get("max_discount_amount")

    if disc_type == "percentage":
        computed = (req.subtotal * disc_val) / 100.0
        if max_disc and computed > max_disc:
            computed = max_disc
    else:
        computed = disc_val

    computed = min(computed, req.subtotal)

    return {
        "success": True,
        "coupon_code": code,
        "discount_type": disc_type,
        "discount_value": disc_val,
        "discount_amount": round(computed, 2),
        "message": f"Coupon '{code}' applied! Saved ₹{round(computed, 2)}"
    }
