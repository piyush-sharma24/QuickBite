from pydantic import BaseModel
from typing import Optional
from typing import Literal


class Order(BaseModel):

    user_id: str

    name: str

    phone: str

    address: str

    payment_method: str

    instructions: Optional[str] = ""

    coupon_code: Optional[str] = None



class OrderStatus(BaseModel):
    status: Literal[
        "Pending",
        "Accepted",
        "Preparing",
        "Ready",
        "Picked Up",
        "Out For Delivery",
        "Delivered",
        "Cancelled"
    ]
    cancelled_by: Optional[str] = None
    cancellation_reason: Optional[str] = None
    updated_by: Optional[str] = None