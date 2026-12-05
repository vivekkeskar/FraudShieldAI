import logging
import json

from uuid import uuid4
from decimal import Decimal

from backend.database.call_repository import (
    save_call_record,
    get_call_record
)

from backend.database.investigation_repository import (
    save_investigation_result,
    get_investigation_result
)

from backend.database.investigation_job_repository import (
    get_investigation_job
)

from backend.workflow.graph import (
    investigate_incident
)


logger = logging.getLogger(__name__)


def format_saved_result(record, cached=False):

    amount = record.get("transaction_amount")

    return {
        "status": "completed",
        "call_id": record["call_id"],
        "fraud_category": record["fraud_category"],
        "transaction_amount": (
            float(amount) if amount is not None else None
        ),
        "incident_description": record["incident_description"],
        "risk_level": record["risk_level"],
        "risk_reason": record["risk_reason"],
        "safety_guidance": record["safety_guidance"],
        "complaint_registered": False,
        "complaint_reference_id": None,
        "human_escalation_required": bool(
            record["human_escalation_required"]
        ),
        "escalation_reason": record["escalation_reason"],
        "callback_requested": bool(
            record["callback_requested"]
        ),
        "final_response": record["final_response"],
        "result_saved": True,
        "cached": cached,
        "error": None,
        "is_simulated": True
    }


def run_call_investigation(
    call_id: str,
    *,
    worker_token=None
):

    if (
        not isinstance(call_id, str)
        or not call_id.strip()
        or len(call_id) > 100
    ):
        raise ValueError("Invalid call ID.")

    try:

        if worker_token is None:

            job = get_investigation_job(call_id)

            if job is not None:
                return {
                    "status": "conflict",
                    "call_id": call_id,
                    "result_saved": False,
                    "error": "Investigation is managed by the job queue.",
                    "is_simulated": True
                }

        existing_result = get_investigation_result(
            call_id
        )

        if existing_result is not None:

            logger.info(
                "Returning existing investigation result."
            )

            return format_saved_result(
                existing_result,
                cached=True
            )

        record = get_call_record(call_id)

        if record is None:

            return {
                "status": "skipped",
                "call_id": call_id,
                "reason": "Call record not found.",
                "is_simulated": True
            }

        transcript = record.get(
            "sanitized_transcript"
        )

        if not transcript or not transcript.strip():

            return {
                "status": "skipped",
                "call_id": call_id,
                "reason": "Conversation transcript unavailable.",
                "is_simulated": True
            }

        logger.info(
            "Starting post-call investigation."
        )

        result = investigate_incident(
            transcript=transcript,
            call_id=call_id,
            registration_authorized=False,
            defer_escalation_storage=True
        )

        if result.get("complaint_registered"):

            raise RuntimeError(
                "Unexpected complaint registration."
            )

        if result.get("error"):

            raise RuntimeError(
                "Investigation operation failed."
            )

        investigation_result = {
            "status": "completed",
            "call_id": call_id,
            "fraud_category": result.get(
                "fraud_category", "Unknown"
            ),
            "transaction_amount": result.get(
                "transaction_amount"
            ),
            "incident_description": result.get(
                "incident_description", ""
            ),
            "risk_level": result.get(
                "risk_level", "Unknown"
            ),
            "risk_reason": result.get(
                "risk_reason"
            ),
            "safety_guidance": result.get(
                "safety_guidance", ""
            ),
            "complaint_registered": False,
            "complaint_reference_id": None,
            "human_escalation_required": result.get(
                "human_escalation_required", False
            ),
            "escalation_reason": result.get(
                "escalation_reason"
            ),
            "callback_requested": result.get(
                "callback_requested", False
            ),
            "final_response": result.get(
                "final_response", ""
            ),
            "error": None,
            "is_simulated": True
        }

        save_investigation_result(
            investigation_result,
            worker_token=worker_token
        )

        saved_record = get_investigation_result(
            call_id
        )

        if saved_record is None:

            raise RuntimeError(
                "Investigation result storage failed."
            )

        logger.info(
            "Investigation completed and stored."
        )

        return format_saved_result(
            saved_record,
            cached=False
        )

    except Exception:

        logger.error(
            "Post-call investigation failed."
        )

        return {
            "status": "failed",
            "call_id": call_id,
            "result_saved": False,
            "error": "Investigation processing failed.",
            "is_simulated": True
        }


def test_investigation_service():

    print(
        "Testing FraudShield Investigation Integration...\n"
    )

    missing_call_id = (
        f"MISSING-TEST-{uuid4().hex[:12]}"
    )

    result = run_call_investigation(
        missing_call_id
    )

    assert result["status"] == "skipped"

    print("Missing call record handling: PASS")

    call_id = (
        f"AUTO-RESULT-TEST-{uuid4().hex[:12]}"
    )

    save_call_record(
        call_id=call_id
    )

    result = run_call_investigation(call_id)

    assert result["status"] == "skipped"

    print("Empty transcript handling: PASS")

    sample_transcript = """
    Customer: I noticed an unauthorized UPI
    transaction of 5000 rupees ten minutes ago.

    Agent: Have you contacted your bank?

    Customer: No, I have not contacted my bank.

    Agent: Please contact your bank immediately
    and report the incident.

    Customer: Please help me register a complaint.

    Agent: This is a simulated assistance system.
    I cannot confirm complaint registration.
    """

    save_call_record(
        call_id=call_id,
        transcript=sample_transcript,
        preferred_language="English",
        duration_seconds=120
    )

    print("Synthetic call record creation: PASS")

    print("\nStarting LangGraph investigation...\n")

    result = run_call_investigation(call_id)

    assert result["status"] == "completed", result

    print("\nLangGraph workflow execution: PASS")

    assert result["fraud_category"] == "UPI Fraud"

    print("Fraud classification: PASS")

    assert result["transaction_amount"] == 5000.0

    print("Transaction amount extraction: PASS")

    assert result["risk_level"] == "High"

    print("Risk assessment: PASS")

    assert result["safety_guidance"].strip()

    print("RAG safety guidance generation: PASS")

    assert result["complaint_registered"] is False
    assert result["complaint_reference_id"] is None

    print("Unauthorized registration prevention: PASS")

    assert result["human_escalation_required"] is True

    print("Human escalation assessment: PASS")

    assert result["result_saved"] is True
    assert result["cached"] is False

    print("Automatic investigation result storage: PASS")

    record = get_investigation_result(call_id)

    assert record is not None
    assert record["fraud_category"] == "UPI Fraud"
    assert record["risk_level"] == "High"

    assert record["transaction_amount"] == Decimal(
        "5000.00"
    )

    print("Database result verification: PASS")

    original_id = record["id"]

    print("\nTesting repeated investigation request...\n")

    cached_result = run_call_investigation(call_id)

    assert cached_result["status"] == "completed"
    assert cached_result["cached"] is True
    assert cached_result["result_saved"] is True

    print("Existing investigation retrieval: PASS")

    assert (
        cached_result["final_response"]
        == result["final_response"]
    )

    print("Cached result consistency: PASS")

    record = get_investigation_result(call_id)

    assert record["id"] == original_id

    print("Duplicate database result protection: PASS")

    output = {
        "call_id": result["call_id"],
        "status": result["status"],
        "fraud_category": result["fraud_category"],
        "transaction_amount": result["transaction_amount"],
        "risk_level": result["risk_level"],
        "complaint_registered": result["complaint_registered"],
        "human_escalation_required": result[
            "human_escalation_required"
        ],
        "result_saved": result["result_saved"],
        "cached_result_available": cached_result["cached"],
        "error": result["error"]
    }

    print("\n" + "=" * 60)
    print("INVESTIGATION INTEGRATION RESULT")
    print("=" * 60)

    print(json.dumps(output, indent=4))

    print(
        "\nInvestigation Integration testing "
        "completed successfully!"
    )


if __name__ == "__main__":

    test_investigation_service()