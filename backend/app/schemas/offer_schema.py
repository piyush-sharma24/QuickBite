from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class OfferCreate(BaseModel):
    restaurant_id: str
    offer_name: str
    offer_type: str  # "percentage", "flat", "bogo", "free_delivery"
    discount_value: float = 0.0
    min_order_amount: float = 0.0
    max_discount_amount: Optional[float] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: bool = True

class OfferUpdate(BaseModel):
    offer_name: Optional[str] = None
    offer_type: Optional[str] = None
    discount_value: Optional[float] = None
    min_order_amount: Optional[float] = None
    max_discount_amount: Optional[float] = None
    is_active: Optional[bool] = None
