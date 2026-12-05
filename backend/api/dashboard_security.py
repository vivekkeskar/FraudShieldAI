from fastapi import Depends, HTTPException, Security
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
    APIKeyHeader
)

from backend.api.security import verify_api_key
from backend.services.auth_service import get_token_user

bearer_scheme = HTTPBearer(auto_error=False)

api_key_scheme = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_dashboard_access(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
    api_key: str | None = Security(api_key_scheme)
):
    if credentials is not None:
        user = get_token_user(credentials.credentials)

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session."
            )

        return user

    if api_key is not None:
        verify_api_key(api_key)
        return {"role": "Service"}

    raise HTTPException(
        status_code=401,
        detail="Authentication required."
    )
