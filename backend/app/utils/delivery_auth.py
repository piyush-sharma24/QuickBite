from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId

from app.utils.jwt_handle import verify_access_token
from app.models.delivery_partner_model import delivery_partner_collection

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/delivery/login")


def get_current_delivery_partner(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate delivery partner credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = verify_access_token(token)
    if payload is None:
        raise credentials_exception

    if payload.get("role") != "delivery_partner":
        raise credentials_exception

    partner_id = payload.get("sub")
    if not partner_id:
        raise credentials_exception

    try:
        oid = ObjectId(partner_id)
    except Exception:
        raise credentials_exception

    partner = delivery_partner_collection.find_one({"_id": oid})
    if not partner:
        raise credentials_exception

    # Only approved partners can use protected routes
    if partner.get("approval_status", "pending") != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not approved yet.",
        )

    partner["_id"] = str(partner["_id"])
    partner.pop("password", None)
    return partner