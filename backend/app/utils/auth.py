from fastapi import Header, HTTPException

from app.utils.jwt_handle import verify_access_token


def get_current_user(

    authorization: str = Header(None)

):

    if authorization is None:

        raise HTTPException(
            status_code=401,
            detail="Token Missing"
        )

    token = authorization.replace(
        "Bearer ",
        ""
    )

    payload = verify_access_token(token)

    if payload is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid Token"
        )

    return payload