from pydantic import BaseModel, EmailStr, Field


class RestaurantOwnerRegister(BaseModel):
    restaurant_id: str
    owner_name: str
    email: EmailStr
    password: str = Field(min_length=8)
    phone: str = Field(pattern=r"^\d{10}$")


class RestaurantOwnerLogin(BaseModel):
    email: EmailStr
    password: str