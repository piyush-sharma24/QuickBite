from pydantic import BaseModel
from typing import Optional


class Restaurant(BaseModel):
    restaurant_name: str
    address: str
    cuisine: str
    phone: str
    opening_time: str
    closing_time: str
    image: str
    is_open: bool = True


class AdminRestaurantCreate(BaseModel):
    restaurant_name: str
    owner_name: Optional[str] = None
    email: Optional[str] = None
    phone: str = "9876543210"
    password: Optional[str] = None
    address: str
    cuisine: str
    opening_time: str = "10:00 AM"
    closing_time: str = "11:00 PM"
    image: str = "default_restaurant.jpg"
    is_open: bool = True



class RestaurantUpdate(BaseModel):
    restaurant_name: str
    address: str
    cuisine: str
    phone: str
    opening_time: str
    closing_time: str
    image: str
    is_open: bool


class RestaurantSettings(BaseModel):
    auto_accept_orders: bool = False
    vacation_mode: bool = False
    minimum_order_amount: float = 0
    preparation_time: int = 20          
    delivery_radius: float = 5          
    notify_new_order: bool = True
    notify_order_ready: bool = True
    notify_new_review: bool = True