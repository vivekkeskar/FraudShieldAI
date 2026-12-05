import json

from backend.database.connection import get_db_connection
from backend.workflow.state import FraudState


def assess_escalation(state: FraudState) -> dict:

    risk_level = state.get("risk_level", "Unknown")

    callback_requested = (
        state.get("callback_requested") is True
    )

    human_requested = (
        state.get("human_escalation_required") is True
    )

    reasons = []

    if risk_level == "Critical":
        reasons.append(
            "Critical fraud risk requires urgent human assistance."
        )

    elif risk_level == "High":
        reasons.append(
            "High-risk fraud incident requires human review."
        )

    if human_requested:
        reasons.append(
            "Human assistance has been requested or identified."
        )

    if callback_requested:
        reasons.append(
            "Customer requested a callback."
        )

    return {
        "human_escalation_required": bool(reasons),
        "escalation_reason": (
            " ".join(reasons) if reasons else None
        ),
        "callback_requested": callback_requested
    }


def process_escalation(state: FraudState) -> dict:

    result = assess_escalation(state)

    if not result["human_escalation_required"]:

        return {
            **result,
            "error": None
        }

    call_id = state.get("call_id", "").strip()

    if not call_id or len(call_id) > 100:

        return {
            **result,
            "error": "A valid call ID is required."
        }

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        cursor = connection.cursor()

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
                state.get(
                    "preferred_language", "Unknown"
                )
            )
        )

        cursor.execute(
            """
            INSERT INTO escalation_requests (
                call_id,
                escalation_reason,
                risk_level,
                callback_requested,
                status
            )
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                call_id = escalation_requests.call_id
            """,
            (
                call_id,
                result["escalation_reason"],
                state.get("risk_level", "Unknown"),
                result["callback_requested"],
                "Pending"
            )
        )

        connection.commit()

        return {
            **result,
            "error": None
        }

    except Exception:

        if connection is not None:
            connection.rollback()

        return {
            **result,
            "error": "Escalation request storage failed."
        }

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


if __name__ == "__main__":

    print("Testing Human Escalation Agent...\n")

    sample_state: FraudState = {
        "call_id": "TEST-CALL-001",
        "fraud_category": "UPI Fraud",
        "risk_level": "High",
        "preferred_language": "English",
        "callback_requested": True
    }

    result = process_escalation(sample_state)

    print(json.dumps(result, indent=4))

    assert result["human_escalation_required"] is True
    assert result["error"] is None

    print("\nHigh-risk escalation: PASS")

    print("\nTesting duplicate escalation prevention...")

    duplicate_result = process_escalation(sample_state)

    assert duplicate_result["error"] is None

    print("Duplicate escalation request: PASS")

    print("\nTesting low-risk incident...")

    low_risk_state: FraudState = {
        "call_id": "TEST-LOW-RISK-001",
        "risk_level": "Low",
        "callback_requested": False
    }

    low_risk_result = process_escalation(
        low_risk_state
    )

    assert (
        low_risk_result["human_escalation_required"]
        is False
    )

    print("Low-risk escalation validation: PASS")

    print("\nTesting critical-risk incident...")

    critical_result = assess_escalation({
        "risk_level": "Critical"
    })

    assert (
        critical_result["human_escalation_required"]
        is True
    )

    print("Critical-risk escalation validation: PASS")

    print("\nTesting explicit human support request...")

    human_result = assess_escalation({
        "risk_level": "Low",
        "human_escalation_required": True
    })

    assert (
        human_result["human_escalation_required"]
        is True
    )

    print("Human support request validation: PASS")

    print(
        "\nHuman Escalation Agent testing "
        "completed successfully!"
    )
    