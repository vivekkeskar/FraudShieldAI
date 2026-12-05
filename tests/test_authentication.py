import secrets
from uuid import uuid4
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database.connection import get_db_connection
from backend.database.user_repository import create_user
from backend.services.auth_service import (
    hash_password,
    JWT_SECRET,
    JWT_ALGORITHM,
    TOKEN_ISSUER,
    TOKEN_AUDIENCE
)


@pytest.fixture
def accounts():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT DATABASE()")
    database = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    assert database == "frashield_test_db".replace(
        "fra", "fraud", 1
    ), "Tests require isolated database."

    prefix = uuid4().hex
    password = secrets.token_urlsafe(24)
    users = {}

    try:
        for role in ("Admin", "Analyst"):
            email = f"{prefix}-{role.lower()}@example.test"

            user_id = create_user(
                full_name=f"Test {role}",
                email=email,
                password_hash=hash_password(password),
                role=role
            )

            users[role] = {
                "id": user_id,
                "email": email,
                "password": password
            }

        yield users

    finally:
        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                "DELETE FROM users WHERE email LIKE %s",
                (f"{prefix}-%@example.test",)
            )
            connection.commit()
        finally:
            cursor.close()
            connection.close()


@pytest.fixture
def client(accounts):
    with TestClient(app) as test_client:
        yield test_client


def login(client, account):
    return client.post(
        "/api/auth/login",
        json={
            "email": account["email"],
            "password": account["password"]
        }
    )


def headers(client, account):
    response = login(client, account)
    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


@pytest.mark.parametrize("role", ["Admin", "Analyst"])
def test_valid_login(client, accounts, role):
    response = login(client, accounts[role])

    assert response.status_code == 200
    assert response.json()["user"]["role"] == role
    assert response.json()["access_token"]
    assert "password_hash" not in response.json()["user"]


def test_invalid_password(client, accounts):
    account = {
        **accounts["Analyst"],
        "password": "Incorrect-password-123"
    }

    assert login(client, account).status_code == 401


def test_unknown_user(client):
    response = login(client, {
        "email": f"{uuid4().hex}@example.test",
        "password": "Unknown-password-123"
    })

    assert response.status_code == 401


def test_missing_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_valid_token(client, accounts):
    response = client.get(
        "/api/auth/me",
        headers=headers(client, accounts["Analyst"])
    )

    assert response.status_code == 200
    assert response.json()["id"] == accounts["Analyst"]["id"]
    assert "password_hash" not in response.json()


def test_expired_token(client, accounts):
    now = datetime.now(timezone.utc)

    token = jwt.encode(
        {
            "sub": str(accounts["Analyst"]["id"]),
            "token_version": 0,
            "iat": now - timedelta(hours=2),
            "exp": now - timedelta(hours=1),
            "iss": TOKEN_ISSUER,
            "aud": TOKEN_AUDIENCE
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


def test_admin_user_access(client, accounts):
    response = client.get(
        "/api/users",
        headers=headers(client, accounts["Admin"])
    )

    assert response.status_code == 200
    assert all(
        "password_hash" not in user
        for user in response.json()["users"]
    )


def test_analyst_user_access_denied(client, accounts):
    response = client.get(
        "/api/users",
        headers=headers(client, accounts["Analyst"])
    )

    assert response.status_code == 403


def test_unauthenticated_user_access(client):
    assert client.get("/api/users").status_code == 401


def test_analyst_write_access_denied(client, accounts):
    auth = headers(client, accounts["Analyst"])
    user_id = accounts["Analyst"]["id"]

    response = client.post(
        "/api/users",
        headers=auth,
        json={
            "full_name": "Unauthorized Account",
            "email": f"{uuid4().hex}@example.test",
            "password": secrets.token_urlsafe(24),
            "role": "Analyst"
        }
    )

    assert response.status_code == 403

    response = client.patch(
        f"/api/users/{user_id}/status",
        headers=auth,
        json={"is_active": False}
    )

    assert response.status_code == 403

    response = client.patch(
        f"/api/users/{user_id}/password",
        headers=auth,
        json={"password": secrets.token_urlsafe(24)}
    )

    assert response.status_code == 403


def test_account_deactivation(client, accounts):
    admin = headers(client, accounts["Admin"])
    analyst = headers(client, accounts["Analyst"])
    user_id = accounts["Analyst"]["id"]

    response = client.patch(
        f"/api/users/{user_id}/status",
        headers=admin,
        json={"is_active": False}
    )

    assert response.status_code == 200
    assert login(client, accounts["Analyst"]).status_code == 401

    assert client.get(
        "/api/auth/me", headers=analyst
    ).status_code == 401


def test_reactivation_revokes_old_token(client, accounts):
    admin = headers(client, accounts["Admin"])
    analyst = headers(client, accounts["Analyst"])
    user_id = accounts["Analyst"]["id"]

    for active in (False, True):
        response = client.patch(
            f"/api/users/{user_id}/status",
            headers=admin,
            json={"is_active": active}
        )
        assert response.status_code == 200

    assert client.get(
        "/api/auth/me", headers=analyst
    ).status_code == 401

    assert login(client, accounts["Analyst"]).status_code == 200


def test_password_reset(client, accounts):
    admin = headers(client, accounts["Admin"])
    analyst = headers(client, accounts["Analyst"])
    user_id = accounts["Analyst"]["id"]
    new_password = secrets.token_urlsafe(24)

    response = client.patch(
        f"/api/users/{user_id}/password",
        headers=admin,
        json={"password": new_password}
    )

    assert response.status_code == 200
    assert login(client, accounts["Analyst"]).status_code == 401

    assert client.get(
        "/api/auth/me", headers=analyst
    ).status_code == 401

    assert login(client, {
        **accounts["Analyst"],
        "password": new_password
    }).status_code == 200


def test_admin_account_protection(client, accounts):
    auth = headers(client, accounts["Admin"])
    user_id = accounts["Admin"]["id"]

    assert client.patch(
        f"/api/users/{user_id}/status",
        headers=auth,
        json={"is_active": False}
    ).status_code == 403

    assert client.patch(
        f"/api/users/{user_id}/password",
        headers=auth,
        json={"password": secrets.token_urlsafe(24)}
    ).status_code == 403


def test_secure_logout(client, accounts):
    auth = headers(client, accounts["Analyst"])

    assert client.post(
        "/api/auth/logout", headers=auth
    ).status_code == 200

    assert client.get(
        "/api/auth/me", headers=auth
    ).status_code == 401

    fresh = headers(client, accounts["Analyst"])

    assert client.get(
        "/api/auth/me", headers=fresh
    ).status_code == 200


def test_stale_logout_preserves_fresh_session(client, accounts):
    old = headers(client, accounts["Analyst"])

    assert client.post(
        "/api/auth/logout", headers=old
    ).status_code == 200

    fresh = headers(client, accounts["Analyst"])

    client.post("/api/auth/logout", headers=old)

    assert client.get(
        "/api/auth/me", headers=fresh
    ).status_code == 200


def test_unauthenticated_logout(client):
    assert client.post("/api/auth/logout").status_code == 401


def test_invalid_logout_token(client):
    response = client.post(
        "/api/auth/logout",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
