from fastapi import APIRouter, HTTPException, status
from bson import ObjectId
from typing import Optional
from pydantic import BaseModel

from app.models.cart_model import cart_collection
from app.models.offer_model import offer_collection
from app.models.coupon_model import coupon_collection, coupon_usage_collection
from app.models.restaurant_model import restaurant_collection
from app.models.order_model import order_collection

router = APIRouter(tags=["Checkout Pricing Engine"])


class CheckoutSummaryRequest(BaseModel):
    user_id: str
    coupon_code: Optional[str] = None


@router.post("/checkout/summary")
def calculate_checkout_summary(req: CheckoutSummaryRequest):
    """
    Production Pricing Engine:
    Subtotal -> Auto Restaurant Offer -> Manual Coupon -> Delivery -> Packaging -> Taxes -> Grand Total
    """
    cart_items = list(cart_collection.find({"user_id": req.user_id}))
    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    first_rest_id = cart_items[0].get("restaurant_id", "")
    rest_doc = None
    if first_rest_id:
        try:
            rest_doc = restaurant_collection.find_one({"_id": ObjectId(first_rest_id)})
            if rest_doc and not rest_doc.get("is_open", True):
                raise HTTPException(
                    status_code=400,
                    detail=f"{rest_doc.get('restaurant_name', 'Restaurant')} is currently closed and not accepting orders."
                )
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e

    subtotal = 0.0
    items_summary = []
    for item in cart_items:
        p = item.get("total_price", 0.0)
        subtotal += p
        items_summary.append({
            "food_name": item.get("food_name"),
            "quantity": item.get("quantity"),
            "price": item.get("price"),
            "total_price": p
        })

    auto_offer_discount = 0.0
    applied_offer_name = None
    delivery_fee = 30.0

    if first_rest_id:
        offers = list(offer_collection.find({"restaurant_id": first_rest_id, "is_active": True}))
        if offers:
            best_offer = offers[0]
            try:
                min_ord = float(best_offer.get("min_order_amount") or 0.0)
            except Exception:
                min_ord = 0.0

            if min_ord > 0 and subtotal < min_ord:
                auto_offer_discount = 0.0
                applied_offer_name = None
            elif subtotal >= min_ord:
                applied_offer_name = best_offer.get("offer_name")
                off_type = best_offer.get("offer_type", "percentage")
                val = float(best_offer.get("discount_value") or 0.0)
                max_d = best_offer.get("max_discount_amount")

                if off_type == "percentage":
                    computed = (subtotal * val) / 100.0
                    if max_d and float(max_d) > 0 and computed > float(max_d):
                        computed = float(max_d)
                    auto_offer_discount = computed
                elif off_type == "flat":
                    auto_offer_discount = val
                elif off_type == "free_delivery":
                    delivery_fee = 0.0

    auto_offer_discount = min(auto_offer_discount, subtotal)
    remaining_subtotal = max(0.0, subtotal - auto_offer_discount)


    coupon_discount = 0.0
    applied_coupon_code = None

    if req.coupon_code:
        code = req.coupon_code.strip().upper()
        c = coupon_collection.find_one({"coupon_code": code, "is_active": True})
        if c:
            min_ord = c.get("min_order_amount", 0.0)
            per_user = c.get("per_user_limit", 1)
            user_usage = coupon_usage_collection.count_documents({"coupon_code": code, "user_id": req.user_id})

            if remaining_subtotal >= min_ord and user_usage < per_user:
                disc_type = c.get("discount_type", "flat")
                disc_val = c.get("discount_value", 0.0)
                max_disc = c.get("max_discount_amount")

                if disc_type == "percentage":
                    computed = (remaining_subtotal * disc_val) / 100.0
                    if max_disc and computed > max_disc:
                        computed = max_disc
                    coupon_discount = computed
                else:
                    coupon_discount = disc_val

                coupon_discount = min(coupon_discount, remaining_subtotal)
                applied_coupon_code = code

    total_discount = auto_offer_discount + coupon_discount
    net_food_total = max(0.0, subtotal - total_discount)

    packaging_fee = 20.0
    taxes = round(net_food_total * 0.05, 2)  

    grand_total = round(net_food_total + delivery_fee + packaging_fee + taxes, 2)

    return {
        "success": True,
        "restaurant_name": rest_doc.get("restaurant_name") if rest_doc else "Restaurant",
        "subtotal": round(subtotal, 2),
        "auto_offer_name": applied_offer_name,
        "auto_offer_discount": round(auto_offer_discount, 2),
        "applied_coupon_code": applied_coupon_code,
        "coupon_discount": round(coupon_discount, 2),
        "total_discount": round(total_discount, 2),
        "delivery_fee": round(delivery_fee, 2),
        "packaging_fee": round(packaging_fee, 2),
        "taxes": taxes,
        "grand_total": grand_total,
        "items": items_summary
    }
