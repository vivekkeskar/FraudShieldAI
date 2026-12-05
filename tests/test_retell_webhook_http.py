import json

import pytest
from uuid import uuid4
from fastapi.testclient import TestClient
from backend.main import app

from backend.api.webhook_security import (
    generate_test_signature
)


WEBHOOK_URL = "/api/webhooks/retell"


def create_payload():

    payload = {
        "event": "call_ended",
        "call": {
            "call_id": f"HTTP-TEST-{uuid4().hex}",
            "transcript": (
                "Customer reported UPI fraud "
                "of 5000 rupees."
            )
        }
    }

    return json.dumps(payload).encode("utf-8")


def send_request(body, signature=None):

    headers = {
        "Content-Type": "application/json"
    }

    if signature is not None:
        headers["X-Retell-Signature"] = signature

    with TestClient(app) as client:
        return client.post(
            WEBHOOK_URL,
            content=body,
            headers=headers
        )


def test_valid_signature():

    body = create_payload()

    signature = generate_test_signature(body)

    response = send_request(body, signature)

    assert response.status_code == 200

    assert response.json()["status"] == "validated"


def test_missing_signature():

    response = send_request(create_payload())

    assert response.status_code == 401


def test_invalid_signature():

    response = send_request(
        create_payload(),
        "invalid-signature"
    )

    assert response.status_code == 401


def test_modified_payload():

    body = create_payload()

    signature = generate_test_signature(body)

    modified_body = body.replace(
        b"5000 rupees",
        b"9000 rupees"
    )

    response = send_request(
        modified_body,
        signature
    )

    assert response.status_code == 401


def test_invalid_json():

    body = b'{"event":'

    signature = generate_test_signature(body)

    response = send_request(body, signature)

    assert response.status_code == 400


def test_unsupported_event():

    body = json.dumps({
        "event": "unknown_event"
    }).encode("utf-8")

    signature = generate_test_signature(body)

    response = send_request(body, signature)

    assert response.status_code == 200

    assert response.json()["status"] == "ignored"


def test_missing_call_id():

    body = json.dumps({
        "event": "call_ended",
        "call": {}
    }).encode("utf-8")

    signature = generate_test_signature(body)

    response = send_request(body, signature)

    assert response.status_code == 400