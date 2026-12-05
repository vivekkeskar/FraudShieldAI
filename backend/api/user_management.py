import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from mysql.connector import IntegrityError

from backend.api.auth import require_admin

from backend.services.auth_service import hash_password

from backend.database.user_repository import (
    list_users,
    create_user,
    get_user_by_id,
    update_user_status,
    update_user_password
)


router = APIRouter(
    prefix="/api/users",
    tags=["User Management"],
    dependencies=[Depends(require_admin)]
)


class CreateUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=12, max_length=128)
    role: Literal["Admin", "Analyst"] = "Analyst"


class UserStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool = Field(strict=True)


class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=12, max_length=128)


@router.get("")
def get_users():
    users = list_users()

    return {
        "total_users": len(users),
        "active_users": sum(
            bool(user["is_active"]) for user in users
        ),
        "inactive_users": sum(
            not bool(user["is_active"]) for user in users
        ),
        "users": users
    }


@router.post("", status_code=201)
def register_user(request: CreateUserRequest):
    name = request.full_name.strip()
    email = request.email.strip().lower()

    if len(name) < 2:
        raise HTTPException(422, "Invalid full name.")

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        raise HTTPException(422, "Invalid email address.")

    try:
        user_id = create_user(
            full_name=name,
            email=email,
            password_hash=hash_password(request.password),
            role=request.role
        )

    except IntegrityError as error:
        if error.errno == 1062:
            raise HTTPException(
                409, "Email address already registered."
            )
        raise HTTPException(503, "Unable to create account.")

    return {
        "message": "Account created successfully.",
        "user_id": user_id,
        "full_name": name,
        "email": email,
        "role": request.role
    }


@router.patch("/{user_id}/status")
def change_status(
    user_id: int,
    request: UserStatusRequest,
    admin=Depends(require_admin)
):
    if user_id == admin["id"]:
        raise HTTPException(
            403, "Cannot modify your own account status."
        )

    user = get_user_by_id(user_id)

    if user is None:
        raise HTTPException(404, "User not found.")

    if user["role"] == "Admin":
        raise HTTPException(
            403, "Administrator accounts are protected."
        )

    update_user_status(user_id, request.is_active)

    return {
        "message": "Account status updated.",
        "user_id": user_id,
        "is_active": request.is_active
    }


@router.patch("/{user_id}/password")
def reset_password(
    user_id: int,
    request: PasswordResetRequest
):
    user = get_user_by_id(user_id)

    if user is None:
        raise HTTPException(404, "User not found.")

    if user["role"] == "Admin":
        raise HTTPException(
            403, "Administrator accounts are protected."
        )

    updated = update_user_password(
        user_id,
        hash_password(request.password)
    )

    if not updated:
        raise HTTPException(
            409, "Unable to update password."
        )

    return {
        "message": "Password reset successfully.",
        "user_id": user_id
    }
