import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

BACKEND_API_KEY = os.getenv("BACKEND_API_KEY", "")


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="FraudShield Backend API Key"
)


def validate_security_config():

    if (
        len(BACKEND_API_KEY) < 32
        or BACKEND_API_KEY.startswith("your_")
    ):
        raise RuntimeError(
            "Backend API key is missing or invalid."
        )


def verify_api_key(
    api_key: str = Security(api_key_header)
):

    try:

        validate_security_config()

    except RuntimeError:

        raise HTTPException(
            status_code=503,
            detail="API security configuration unavailable."
        )

    if not api_key:

        raise HTTPException(
            status_code=401,
            detail="API key is required."
        )

    if not secrets.compare_digest(
        api_key.encode("utf-8"),
        BACKEND_API_KEY.encode("utf-8")
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid API key."
        )

    return True


def test_api_security():

    print("Testing FraudShield API Security...\n")

    validate_security_config()

    print("Security configuration: PASS")

    assert verify_api_key(BACKEND_API_KEY) is True

    print("Valid API key authentication: PASS")

    try:

        verify_api_key("invalid-test-key")

    except HTTPException as error:

        assert error.status_code == 401

        print("Invalid API key rejection: PASS")

    else:

        raise AssertionError(
            "Invalid API key was accepted."
        )

    try:

        verify_api_key(None)

    except HTTPException as error:

        assert error.status_code == 401

        print("Missing API key rejection: PASS")

    else:

        raise AssertionError(
            "Missing API key was accepted."
        )

    print("\nAPI Security testing completed successfully!")


if __name__ == "__main__":
    test_api_security()