from pydantic import BaseModel


class MenuItem(BaseModel):
    restaurant_id: str
    food_name: str
    description: str
    category: str
    price: float
    preparation_time: int
    available: bool
    image:str