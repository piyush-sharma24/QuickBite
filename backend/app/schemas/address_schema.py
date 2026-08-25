from pydantic import BaseModel, Field
from typing import Optional


class AddressCreate(BaseModel):

    user_id: str

    full_name: str = Field(..., min_length=2)

    phone: str = Field(..., min_length=10, max_length=10)

    house: str

    area: str

    city: str

    state: str

    pincode: str = Field(..., min_length=6, max_length=6)

    address_type: str

    is_default: bool = False


class AddressUpdate(BaseModel):

    full_name: Optional[str] = None

    phone: Optional[str] = None

    house: Optional[str] = None

    area: Optional[str] = None

    city: Optional[str] = None

    state: Optional[str] = None

    pincode: Optional[str] = None

    address_type: Optional[str] = None

    is_default: Optional[bool] = None