import hashlib
import hmac
import re
import time

from fastapi import HTTPException

from backend.config import RETELL_API_KEY


MAX_SIGNATURE_AGE_MS = 5 * 60 * 1000

SIGNATURE_PATTERN = re.compile(
    r"v=([0-9]{13}),d=([a-fA-F0-9]{64})"
)


def verify_retell_signature(
    raw_body: bytes,
    signature: str | None
) -> bool:

    if not RETELL_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Webhook security configuration unavailable."
        )

    if not signature:
        raise HTTPException(
            status_code=401,
            detail="Retell signature is required."
        )

    match = SIGNATURE_PATTERN.fullmatch(signature)

    if not match:
        raise HTTPException(
            status_code=401,
            detail="Invalid Retell signature format."
        )

    timestamp, received_digest = match.groups()

    current_timestamp = int(time.time() * 1000)

    signature_age = abs(
        current_timestamp - int(timestamp)
    )

    if signature_age > MAX_SIGNATURE_AGE_MS:
        raise HTTPException(
            status_code=401,
            detail="Retell webhook signature expired."
        )

    signed_message = (
        raw_body + timestamp.encode("utf-8")
    )

    expected_digest = hmac.new(
        RETELL_API_KEY.encode("utf-8"),
        signed_message,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_digest,
        received_digest.lower()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid Retell webhook signature."
        )

    return True


def generate_test_signature(
    raw_body: bytes,
    timestamp: int | None = None
) -> str:

    if timestamp is None:
        timestamp = int(time.time() * 1000)

    timestamp_string = str(timestamp)

    signed_message = (
        raw_body + timestamp_string.encode("utf-8")
    )

    digest = hmac.new(
        RETELL_API_KEY.encode("utf-8"),
        signed_message,
        hashlib.sha256
    ).hexdigest()

    return f"v={timestamp_string},d={digest}"


def expect_rejection(
    body: bytes,
    signature: str | None,
    label: str
):

    try:

        verify_retell_signature(
            body,
            signature
        )

    except HTTPException as error:

        assert error.status_code == 401

        print(f"{label}: PASS")

    else:

        raise AssertionError(
            f"{label}: FAILED"
        )


def test_webhook_security():

    print("Testing FraudShield Webhook Security...\n")

    assert RETELL_API_KEY

    print("Retell API key configuration: PASS")

    sample_body = (
        b'{"event":"call_ended",'
        b'"call":{"call_id":"WEBHOOK-TEST-001"}}'
    )

    valid_signature = generate_test_signature(
        sample_body
    )

    assert verify_retell_signature(
        sample_body,
        valid_signature
    ) is True

    print("Valid webhook signature: PASS")

    expect_rejection(
        sample_body,
        "invalid-signature",
        "Invalid signature rejection"
    )

    expect_rejection(
        sample_body,
        None,
        "Missing signature rejection"
    )

    modified_body = sample_body.replace(
        b"WEBHOOK-TEST-001",
        b"WEBHOOK-TEST-999"
    )

    expect_rejection(
        modified_body,
        valid_signature,
        "Modified payload rejection"
    )

    timestamp = int(time.time() * 1000)

    wrong_signature = (
        f"v={timestamp},d={'0' * 64}"
    )

    expect_rejection(
        sample_body,
        wrong_signature,
        "Incorrect HMAC rejection"
    )

    old_timestamp = (
        int(time.time() * 1000) - 600000
    )

    expired_signature = generate_test_signature(
        sample_body,
        old_timestamp
    )

    expect_rejection(
        sample_body,
        expired_signature,
        "Expired signature rejection"
    )

    future_timestamp = (
        int(time.time() * 1000) + 600000
    )

    future_signature = generate_test_signature(
        sample_body,
        future_timestamp
    )

    expect_rejection(
        sample_body,
        future_signature,
        "Future timestamp rejection"
    )

    print(
        "\nWebhook Security testing completed successfully!"
    )


if __name__ == "__main__":

    test_webhook_security()