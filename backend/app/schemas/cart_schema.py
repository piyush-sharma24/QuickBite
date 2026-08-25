from pydantic import BaseModel

class CartItem(BaseModel):
    user_id: str
    restaurant_id:str
    menu_id:str
    quantity:int
