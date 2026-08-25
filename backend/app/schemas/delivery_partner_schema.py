from pydantic import BaseModel, EmailStr
from typing import Optional


class DeliveryPartnerRegister(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    password: str
    vehicle_type: str          # Bike / Scooter / etc.
    vehicle_number: str
    # photo URLs set after upload (Django/FastAPI upload)
    license_photo: str = ""
    profile_photo: str = ""


class DeliveryPartnerLogin(BaseModel):
    email: EmailStr
    password: str


class DeliveryPartnerApproval(BaseModel):
    status: str   # "approved" | "rejected"
    note: Optional[str] = None