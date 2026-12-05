import os
import secrets
from pathlib import Path
from datetime import datetime, timedelta, timezone

import jwt

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from dotenv import load_dotenv

from backend.database.user_repository import (
    get_user_by_email,
    get_user_by_id
)

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = "HS256"
TOKEN_EXPIRY_MINUTES = 60
TOKEN_ISSUER = "fraudshield"
TOKEN_AUDIENCE = "fraudshield-dashboard"

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


def hash_password(password):
    if not 12 <= len(password) <= 128:
        raise ValueError("Password must contain 12-128 characters.")

    return hasher.hash(password)


def public_user(user):
    return {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"]
    }


def authenticate_user(email, password):
    user = get_user_by_email(email)

    password_hash = (
        user["password_hash"] if user else DUMMY_HASH
    )

    try:
        valid = hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return None

    if not valid or not user or not user["is_active"]:
        return None

    return {
        **public_user(user),
        "token_version": user["token_version"]
    }


def validate_secret():
    if len(JWT_SECRET) < 64:
        raise RuntimeError("JWT secret is not configured securely.")


def create_access_token(user):
    validate_secret()

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user["id"]),
        "token_version": user["token_version"],
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRY_MINUTES),
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


def get_token_user(token):
    validate_secret()

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=TOKEN_ISSUER,
            audience=TOKEN_AUDIENCE,
            options={
                "require": ["sub", "iat", "exp", "iss", "aud", "token_version"]
            }
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None

    if type(payload["token_version"]) is not int:
        return None

    user = get_user_by_id(user_id)

    if user and payload["token_version"] != user["token_version"]:
        return None

    if not user or not user["is_active"]:
        return None

    return public_user(user)
