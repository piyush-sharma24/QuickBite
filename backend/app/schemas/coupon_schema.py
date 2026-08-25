from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CouponCreate(BaseModel):
    coupon_code: str
    description: str
    discount_type: str  # "percentage", "flat"
    discount_value: float
    min_order_amount: float = 0.0
    max_discount_amount: Optional[float] = None
    expiry_date: Optional[datetime] = None
    max_usage_limit: int = 1000
    per_user_limit: int = 1
    restaurant_id: Optional[str] = None
    first_order_only: bool = False
    is_active: bool = True

class CouponApplyRequest(BaseModel):
    user_id: str
    coupon_code: str
    subtotal: float
    restaurant_id: Optional[str] = None
