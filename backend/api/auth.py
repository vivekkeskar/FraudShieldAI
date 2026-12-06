from backend.services.login_limiter import login_guard
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, ConfigDict

from backend.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_token_user,
    TOKEN_EXPIRY_MINUTES
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

bearer_scheme = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="Invalid or expired credentials.",
        headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    if credentials is None:
        raise unauthorized()

    user = get_token_user(credentials.credentials)

    if user is None:
        raise unauthorized()

    return user


def require_admin(user=Depends(get_current_user)):
    if user["role"] != "Admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required."
        )

    return user


@router.post("/login")
def login(request: LoginRequest):
    with login_guard(request.email):
        user = authenticate_user(
            request.email,
            request.password
        )

    if user is None:
        raise unauthorized()

    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "expires_in": TOKEN_EXPIRY_MINUTES * 60,
        "user": user
    }


@router.get("/me")
def current_user(user=Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    import jwt

    from backend.services.auth_service import (
        JWT_SECRET,
        JWT_ALGORITHM,
        TOKEN_ISSUER,
        TOKEN_AUDIENCE,
        validate_secret
    )

    from backend.database.user_repository import revoke_user_sessions

    if credentials is None:
        raise unauthorized()

    validate_secret()

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=TOKEN_ISSUER,
            audience=TOKEN_AUDIENCE,
            options={
                "require": [
                    "sub", "iat", "exp",
                    "iss", "aud", "token_version"
                ]
            }
        )

        user_id = int(payload["sub"])
        version = payload["token_version"]

        if type(version) is not int:
            raise unauthorized()

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized()

    try:
        revoke_user_sessions(user_id, version)
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Session revocation unavailable."
        )

    return {"message": "Signed out successfully"}
