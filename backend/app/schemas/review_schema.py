from pydantic import BaseModel
from typing import Optional


class Review(BaseModel):
    order_id: str
    user_id: str
    restaurant_id: str
    rating: int
    review: str

