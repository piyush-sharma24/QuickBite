from pydantic import BaseModel


class UpdateProfile(BaseModel):
    full_name: str
    phone: str


class ChangePassword(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str