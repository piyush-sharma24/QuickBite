from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId

from app.utils.jwt_handle import verify_access_token
from app.models.restaurant_owner_model import restaurant_owner_collection

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/restaurant/login")


def get_current_restaurant(token: str = Depends(oauth2_scheme)):

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate restaurant credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    print("TOKEN:", token)

    payload = verify_access_token(token)

    print("PAYLOAD:", payload)

    if payload is None:
        print("Payload is None")
        raise credentials_exception

    owner_id = payload.get("sub")

    print("OWNER ID:", owner_id)

    owner = restaurant_owner_collection.find_one(
        {"_id": ObjectId(owner_id)}
    )

    print("OWNER:", owner)

    if owner is None:
        print("Owner not found")
        raise credentials_exception

    owner["_id"] = str(owner["_id"])

    return owner