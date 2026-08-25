from fastapi import Header, HTTPException
from app.utils.jwt_handle import verify_access_token


def get_current_admin(authorization: str = Header(None)):

    if authorization is None:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated"
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    token = authorization.split(" ")[1]

    payload = verify_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Token expired or invalid"
        )

    if payload.get("role") != "Super Admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    return payload