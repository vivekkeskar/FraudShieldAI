import json
from uuid import uuid4
from datetime import datetime, timezone

from backend.database.connection import get_db_connection
from backend.workflow.state import FraudState


VALID_FRAUD_CATEGORIES = {
    "Unauthorized Transaction",
    "UPI Fraud",
    "Card Fraud",
    "Phishing",
    "Identity Theft",
    "Account Takeover",
    "ATM Fraud",
    "Other"
}


def generate_reference_id():

    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    unique_id = uuid4().hex[:16].upper()

    return f"FS-{date}-{unique_id}"


def registration_failed(message):

    return {
        "complaint_registered": False,
        "complaint_reference_id": None,
        "error": message
    }


def register_complaint(state: FraudState) -> dict:

    if state.get("customer_confirmed") is not True:

        return registration_failed(
            "Customer confirmation is required."
        )

    call_id = state.get("call_id", "").strip()

    fraud_category = state.get(
        "fraud_category", "Unknown"
    )

    incident_description = state.get(
        "incident_description", ""
    ).strip()

    if not call_id or len(call_id) > 100:

        return registration_failed(
            "A valid call ID is required."
        )

    if fraud_category not in VALID_FRAUD_CATEGORIES:

        return registration_failed(
            "A valid fraud category is required."
        )

    if not incident_description:

        return registration_failed(
            "Incident description is required."
        )

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            INSERT INTO call_records (
                call_id,
                preferred_language
            )
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                call_id = call_records.call_id
            """,
            (
                call_id,
                state.get("preferred_language", "Unknown")
            )
        )

        cursor.execute(
            """
            SELECT complaint_reference_id
            FROM fraud_complaints
            WHERE call_id = %s
            """,
            (call_id,)
        )

        existing_complaint = cursor.fetchone()

        if existing_complaint:

            connection.commit()

            return {
                "complaint_registered": True,
                "complaint_reference_id": (
                    existing_complaint[
                        "complaint_reference_id"
                    ]
                ),
                "error": None
            }

        reference_id = generate_reference_id()

        cursor.execute(
            """
            INSERT INTO fraud_complaints (
                complaint_reference_id,
                call_id,
                fraud_category,
                classification_reason,
                transaction_amount,
                transaction_time,
                incident_description,
                bank_contacted,
                risk_level,
                risk_reason,
                safety_guidance,
                customer_confirmed,
                status,
                is_simulated
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s
            )
            """,
            (
                reference_id,
                call_id,
                fraud_category,
                state.get("classification_reason"),
                state.get("transaction_amount"),
                state.get("transaction_time"),
                incident_description,
                state.get("bank_contacted"),
                state.get("risk_level", "Unknown"),
                state.get("risk_reason"),
                state.get("safety_guidance"),
                True,
                "Registered",
                True
            )
        )

        connection.commit()

        return {
            "complaint_registered": True,
            "complaint_reference_id": reference_id,
            "error": None
        }

    except Exception:

        if connection is not None:
            connection.rollback()

        return registration_failed(
            "Complaint registration failed."
        )

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


if __name__ == "__main__":

    sample_state: FraudState = {
        "call_id": "TEST-CALL-001",
        "preferred_language": "English",
        "fraud_category": "UPI Fraud",
        "classification_reason": (
            "Reported unauthorized UPI transaction."
        ),
        "transaction_amount": 5000.0,
        "transaction_time": "10 minutes ago",
        "incident_description": (
            "Customer reported an unauthorized "
            "UPI transaction of INR 5000."
        ),
        "bank_contacted": False,
        "risk_level": "High",
        "risk_reason": (
            "Reported unauthorized financial transaction."
        ),
        "safety_guidance": (
            "Contact the bank through official channels "
            "and report financial cyber fraud."
        ),
        "customer_confirmed": True
    }

    print("Testing Complaint Registration Agent...\n")

    result = register_complaint(sample_state)

    print(json.dumps(result, indent=4))

    assert result["complaint_registered"] is True
    assert result["complaint_reference_id"] is not None

    print("\nTesting duplicate complaint prevention...")

    duplicate_result = register_complaint(sample_state)

    assert duplicate_result["complaint_registered"] is True

    assert (
        result["complaint_reference_id"]
        == duplicate_result["complaint_reference_id"]
    )

    print("Duplicate complaint prevention: PASS")

    print("\nTesting unconfirmed complaint...")

    unconfirmed_state = {
        **sample_state,
        "call_id": "TEST-CALL-002",
        "customer_confirmed": False
    }

    unconfirmed_result = register_complaint(
        unconfirmed_state
    )

    assert unconfirmed_result["complaint_registered"] is False

    assert unconfirmed_result["complaint_reference_id"] is None

    print("Customer confirmation validation: PASS")

    print(
        "\nComplaint registration testing "
        "completed successfully!"
    )
    