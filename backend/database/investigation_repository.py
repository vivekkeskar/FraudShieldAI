from decimal import Decimal, InvalidOperation
from uuid import uuid4

from backend.database.connection import get_db_connection

from backend.database.call_repository import (
    save_call_record
)

from backend.api.privacy import sanitize_transcript

from backend.database.investigation_job_repository import (
    WORKER_LEASE_SECONDS
)


class WorkerOwnershipError(RuntimeError):
    pass


VALID_FRAUD_CATEGORIES = {
    "Unauthorized Transaction",
    "UPI Fraud",
    "Card Fraud",
    "Phishing",
    "Identity Theft",
    "Account Takeover",
    "ATM Fraud",
    "Other",
    "Unknown"
}

VALID_RISK_LEVELS = {
    "Critical",
    "High",
    "Medium",
    "Low",
    "Unknown"
}


def sanitize_text(value):

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Invalid text value.")

    return sanitize_transcript(value)[
        "sanitized_transcript"
    ]


def validate_amount(value):

    if value is None:
        return None

    try:

        amount = Decimal(str(value))

    except (InvalidOperation, ValueError):

        raise ValueError("Invalid transaction amount.")

    if (
        not amount.is_finite()
        or amount < 0
        or amount > Decimal("9999999999999.99")
    ):
        raise ValueError("Invalid transaction amount.")

    return amount


def validate_call_id(call_id):

    if (
        not isinstance(call_id, str)
        or not call_id.strip()
        or len(call_id) > 100
    ):
        raise ValueError("Invalid call ID.")


def save_investigation_result(
    result: dict,
    *,
    worker_token=None
):

    if worker_token is not None and (
        not isinstance(worker_token, str)
        or not worker_token.strip()
    ):
        raise ValueError("Invalid worker token.")

    if not isinstance(result, dict):
        raise ValueError("Invalid investigation result.")

    if result.get("status") != "completed":

        raise ValueError(
            "Only completed investigations can be saved."
        )

    if result.get("error"):

        raise ValueError(
            "Investigation contains an error."
        )

    if (
        result.get("is_simulated") is not True
        or result.get("complaint_registered") is not False
        or result.get("complaint_reference_id") is not None
    ):

        raise ValueError(
            "Invalid simulated investigation result."
        )

    call_id = result.get("call_id")

    validate_call_id(call_id)

    fraud_category = result.get(
        "fraud_category", "Unknown"
    )

    risk_level = result.get(
        "risk_level", "Unknown"
    )

    if fraud_category not in VALID_FRAUD_CATEGORIES:
        raise ValueError("Invalid fraud category.")

    if risk_level not in VALID_RISK_LEVELS:
        raise ValueError("Invalid risk level.")

    transaction_amount = validate_amount(
        result.get("transaction_amount")
    )

    incident_description = sanitize_text(
        result.get("incident_description", "")
    )

    if not incident_description or not incident_description.strip():

        raise ValueError(
            "Incident description is required."
        )

    risk_reason = sanitize_text(
        result.get("risk_reason")
    )

    safety_guidance = sanitize_text(
        result.get("safety_guidance")
    )

    escalation_reason = sanitize_text(
        result.get("escalation_reason")
    )

    final_response = sanitize_text(
        result.get("final_response")
    )

    human_escalation_required = result.get(
        "human_escalation_required", False
    )

    callback_requested = result.get(
        "callback_requested", False
    )

    if type(human_escalation_required) is not bool:

        raise ValueError(
            "Invalid human escalation value."
        )

    if type(callback_requested) is not bool:

        raise ValueError(
            "Invalid callback value."
        )

    connection = get_db_connection()
    cursor = None

    try:

        connection.start_transaction()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id
            FROM call_records
            WHERE call_id = %s
            FOR UPDATE
            """,
            (call_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Call record not found.")

        if worker_token is None:

            cursor.execute(
                """
                SELECT id
                FROM investigation_jobs
                WHERE call_id = %s
                FOR UPDATE
                """,
                (call_id,)
            )

            if cursor.fetchone() is not None:
                raise WorkerOwnershipError(
                    "Queued investigation requires worker ownership."
                )

        else:

            cursor.execute(
                """
                SELECT id
                FROM investigation_jobs
                WHERE call_id = %s
                  AND worker_token = %s
                  AND status = 'Processing'
                  AND updated_at >
                      TIMESTAMPADD(SECOND, -%s, NOW())
                FOR UPDATE
                """,
                (
                    call_id,
                    worker_token,
                    WORKER_LEASE_SECONDS
                )
            )

            if cursor.fetchone() is None:
                raise WorkerOwnershipError(
                    "Worker ownership expired or invalid."
                )

        cursor.execute(
            """
            INSERT INTO investigation_results (
                call_id,
                fraud_category,
                transaction_amount,
                incident_description,
                risk_level,
                risk_reason,
                safety_guidance,
                human_escalation_required,
                escalation_reason,
                callback_requested,
                final_response,
                is_simulated
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, TRUE
            )
            ON DUPLICATE KEY UPDATE
                id = id
            """,
            (
                call_id,
                fraud_category,
                transaction_amount,
                incident_description,
                risk_level,
                risk_reason,
                safety_guidance,
                human_escalation_required,
                escalation_reason,
                callback_requested,
                final_response
            )
        )

        cursor.execute(
            '''
            SELECT human_escalation_required,
                   escalation_reason,
                   risk_level,
                   callback_requested
            FROM investigation_results
            WHERE call_id = %s
            ''',
            (call_id,)
        )

        stored_result = cursor.fetchone()

        if stored_result is None:
            raise RuntimeError(
                "Investigation result unavailable."
            )

        if stored_result[0]:

            cursor.execute(
                '''
                INSERT INTO escalation_requests (
                    call_id,
                    escalation_reason,
                    risk_level,
                    callback_requested,
                    status
                )
                VALUES (%s, %s, %s, %s, 'Pending')
                ON DUPLICATE KEY UPDATE
                    call_id = escalation_requests.call_id
                ''',
                (
                    call_id,
                    stored_result[1] or "Human review required.",
                    stored_result[2],
                    stored_result[3]
                )
            )

        connection.commit()

        return {
            "saved": True,
            "call_id": call_id
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def get_investigation_result(call_id):

    validate_call_id(call_id)

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *
            FROM investigation_results
            WHERE call_id = %s
            """,
            (call_id,)
        )

        return cursor.fetchone()

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def test_investigation_repository():

    print(
        "Testing FraudShield Investigation Repository...\n"
    )

    call_id = (
        f"RESULT-TEST-{uuid4().hex[:12]}"
    )

    save_call_record(
        call_id=call_id
    )

    print("Test call record creation: PASS")

    sample_result = {
        "status": "completed",
        "call_id": call_id,
        "fraud_category": "UPI Fraud",
        "transaction_amount": 5000.0,
        "incident_description": (
            "Customer reported unauthorized UPI "
            "transaction of 5000 rupees. "
            "My OTP is 123456."
        ),
        "risk_level": "High",
        "risk_reason": (
            "Reported unauthorized financial transaction."
        ),
        "safety_guidance": (
            "Contact the bank immediately "
            "and report financial cyber fraud."
        ),
        "human_escalation_required": True,
        "escalation_reason": (
            "High-risk incident requires human assistance."
        ),
        "callback_requested": False,
        "final_response": (
            "Simulated UPI fraud investigation completed."
        ),
        "complaint_registered": False,
        "complaint_reference_id": None,
        "error": None,
        "is_simulated": True
    }

    result = save_investigation_result(
        sample_result
    )

    assert result["saved"] is True

    print("Investigation result storage: PASS")

    record = get_investigation_result(call_id)

    assert record is not None
    assert record["call_id"] == call_id

    print("Investigation result retrieval: PASS")

    assert record["fraud_category"] == "UPI Fraud"

    print("Fraud category preservation: PASS")

    assert record["transaction_amount"] == Decimal(
        "5000.00"
    )

    print("Transaction amount preservation: PASS")

    assert record["risk_level"] == "High"

    print("Risk level preservation: PASS")

    assert "123456" not in (
        record["incident_description"]
    )

    assert "[REDACTED_OTP]" in (
        record["incident_description"]
    )

    print("Investigation privacy protection: PASS")

    assert bool(
        record["human_escalation_required"]
    ) is True

    print("Escalation information storage: PASS")

    original_id = record["id"]

    duplicate_result = {
        **sample_result,
        "transaction_amount": 9000.0
    }

    save_investigation_result(
        duplicate_result
    )

    record = get_investigation_result(call_id)

    assert record["id"] == original_id

    assert record["transaction_amount"] == Decimal(
        "5000.00"
    )

    print("Duplicate result protection: PASS")

    try:

        save_investigation_result({
            **sample_result,
            "status": "failed"
        })

    except ValueError:

        print("Failed investigation rejection: PASS")

    else:

        raise AssertionError(
            "Failed investigation was accepted."
        )

    try:

        save_investigation_result({
            **sample_result,
            "transaction_amount": -500
        })

    except ValueError:

        print("Invalid transaction amount rejection: PASS")

    else:

        raise AssertionError(
            "Invalid transaction amount was accepted."
        )

    try:

        save_investigation_result({
            **sample_result,
            "complaint_registered": True
        })

    except ValueError:

        print("Unauthorized complaint result rejection: PASS")

    else:

        raise AssertionError(
            "Unauthorized complaint result was accepted."
        )

    print(f"\nTest Call ID: {call_id}")

    print(
        "\nInvestigation Repository testing "
        "completed successfully!"
    )


if __name__ == "__main__":

    test_investigation_repository()
    