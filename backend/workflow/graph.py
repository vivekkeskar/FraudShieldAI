import json
from uuid import uuid4

from langgraph.graph import StateGraph, START, END

from backend.workflow.state import FraudState
from backend.api.privacy import sanitize_transcript

from backend.agents.incident_extraction_agent import (
    extract_incident
)
from backend.agents.fraud_classification_agent import (
    classify_fraud
)
from backend.agents.risk_assessment_agent import (
    assess_risk
)
from backend.agents.safety_guidance_agent import (
    generate_safety_guidance
)
from backend.agents.complaint_registration_agent import (
    register_complaint
)
from backend.agents.human_escalation_agent import (
    process_escalation,
    assess_escalation
)


def extraction_node(state: FraudState):

    print("Agent 1: Extracting incident details...")

    result = extract_incident(state)

    result["customer_confirmed"] = (
        state.get("customer_confirmed") is True
        and result.get("customer_confirmed") is True
    )

    return result


def classification_node(state: FraudState):

    print("Agent 2: Classifying fraud incident...")

    return classify_fraud(state)


def risk_node(state: FraudState):

    print("Agent 3: Assessing fraud risk...")

    return assess_risk(state)


def safety_guidance_node(state: FraudState):

    print("Agent 4: Generating RAG safety guidance...")

    return generate_safety_guidance(state)


def complaint_router(state: FraudState):

    if (
        state.get("customer_confirmed") is True
        and state.get("fraud_category")
        not in (None, "", "Unknown")
    ):
        return "register"

    return "skip"


def complaint_node(state: FraudState):

    print("Agent 5: Registering simulated complaint...")

    return register_complaint(state)


def skip_complaint_node(state: FraudState):

    print("Agent 5: Complaint registration skipped.")

    return {
        "complaint_registered": False,
        "complaint_reference_id": None
    }


def escalation_node(state: FraudState):

    print("Agent 6: Processing human escalation...")

    if state.get("defer_escalation_storage") is True:
        result = assess_escalation(state)
        result["error"] = None
    else:
        result = process_escalation(state)

    errors = [
        error
        for error in (
            state.get("error"),
            result.get("error")
        )
        if error
    ]

    result["error"] = "; ".join(errors) or None

    return result


def final_response_node(state: FraudState):

    print("Generating final investigation response...")

    response = [
        "FraudShield AI - Incident Investigation",
        "",
        f"Fraud Category: {state.get('fraud_category', 'Unknown')}",
        f"Risk Level: {state.get('risk_level', 'Unknown')}",
        "",
        "Incident Summary:",
        state.get("incident_description", ""),
        "",
        "Safety Guidance:",
        state.get("safety_guidance", ""),
        ""
    ]

    amount = state.get("transaction_amount")

    if amount is not None:

        response.append(
            f"Transaction Amount: INR {amount:,.2f}"
        )

    if state.get("complaint_registered"):

        response.append(
            "Simulated Complaint Status: Registered"
        )

        response.append(
            "Complaint Reference: "
            f"{state.get('complaint_reference_id')}"
        )

    else:

        response.append(
            "Complaint Status: Not registered"
        )

    if state.get("human_escalation_required"):

        response.append("Human Assistance: Required")

        response.append(
            state.get("escalation_reason") or ""
        )

    else:

        response.append(
            "Human Assistance: Not required by current assessment"
        )

    if state.get("callback_requested"):

        response.append(
            "Callback requested; not scheduled."
        )

    if state.get("error"):

        response.append(
            "One or more backend operations failed."
        )

    response.append(
        "\nThis is a simulated banking assistance system."
    )

    return {
        "final_response": "\n".join(response)
    }


def build_workflow():

    workflow = StateGraph(FraudState)

    workflow.add_node(
        "extract_incident", extraction_node
    )

    workflow.add_node(
        "classify_fraud", classification_node
    )

    workflow.add_node(
        "assess_risk", risk_node
    )

    workflow.add_node(
        "safety_guidance", safety_guidance_node
    )

    workflow.add_node(
        "register_complaint", complaint_node
    )

    workflow.add_node(
        "skip_complaint", skip_complaint_node
    )

    workflow.add_node(
        "human_escalation", escalation_node
    )

    workflow.add_node(
        "final_response", final_response_node
    )

    workflow.add_edge(
        START, "extract_incident"
    )

    workflow.add_edge(
        "extract_incident", "classify_fraud"
    )

    workflow.add_edge(
        "classify_fraud", "assess_risk"
    )

    workflow.add_edge(
        "assess_risk", "safety_guidance"
    )

    workflow.add_conditional_edges(
        "safety_guidance",
        complaint_router,
        {
            "register": "register_complaint",
            "skip": "skip_complaint"
        }
    )

    workflow.add_edge(
        "register_complaint", "human_escalation"
    )

    workflow.add_edge(
        "skip_complaint", "human_escalation"
    )

    workflow.add_edge(
        "human_escalation", "final_response"
    )

    workflow.add_edge(
        "final_response", END
    )

    return workflow.compile()


fraud_workflow = build_workflow()


def investigate_incident(
    transcript: str,
    call_id: str,
    *,
    registration_authorized: bool = False,
    defer_escalation_storage: bool = False
):

    if not transcript.strip():

        raise ValueError(
            "Conversation transcript is required."
        )

    if not call_id.strip() or len(call_id) > 100:

        raise ValueError(
            "A valid call ID is required."
        )

    print("Privacy Check: Sanitizing transcript...")

    privacy_result = sanitize_transcript(transcript)

    if privacy_result["sensitive_information_detected"]:

        print(
            "Privacy Check: Sensitive information redacted."
        )

        print(
            "Detected categories:",
            ", ".join(
                privacy_result["detected_categories"]
            )
        )

    else:

        print(
            "Privacy Check: No matching sensitive patterns detected."
        )

    initial_state: FraudState = {
        "call_id": call_id,
        "transcript": privacy_result["sanitized_transcript"],
        "customer_confirmed": registration_authorized,
        "defer_escalation_storage": defer_escalation_storage,
        "complaint_registered": False,
        "complaint_reference_id": None,
        "human_escalation_required": False,
        "callback_requested": False,
        "error": None
    }

    return fraud_workflow.invoke(initial_state)


if __name__ == "__main__":

    print("Testing FraudShield Privacy Integration...\n")

    sample_transcript = """
    Customer: I noticed an unauthorized UPI transaction
    of 7500 rupees twenty minutes ago.

    Customer: My OTP is 654321.
    My UPI PIN is 4321.
    My email is test@example.com.

    Agent: Have you contacted your bank?

    Customer: No, I haven't contacted my bank yet.
    Please help me with this fraud.
    """

    test_call_id = f"PRIVACY-TEST-{uuid4().hex[:12]}"

    result = investigate_incident(
        transcript=sample_transcript,
        call_id=test_call_id,
        registration_authorized=False
    )

    sanitized = result["transcript"]

    assert "654321" not in sanitized
    assert "4321" not in sanitized
    assert "test@example.com" not in sanitized

    assert "[REDACTED_OTP]" in sanitized
    assert "[REDACTED_PIN]" in sanitized
    assert "[REDACTED_EMAIL]" in sanitized

    assert result["transaction_amount"] == 7500.0
    assert result["fraud_category"] == "UPI Fraud"
    assert result["complaint_registered"] is False
    assert result["error"] is None

    print("\n" + "=" * 60)
    print("PRIVACY INTEGRATION RESULT")
    print("=" * 60)

    output = {
        "call_id": result.get("call_id"),
        "sanitized_transcript": sanitized,
        "fraud_category": result.get("fraud_category"),
        "transaction_amount": result.get("transaction_amount"),
        "risk_level": result.get("risk_level"),
        "complaint_registered": result.get(
            "complaint_registered"
        ),
        "human_escalation_required": result.get(
            "human_escalation_required"
        ),
        "error": result.get("error")
    }

    print(json.dumps(output, indent=4))

    print("\nSensitive information redaction: PASS")
    print("Transaction amount preservation: PASS")
    print("Fraud classification: PASS")
    print("Unauthorized registration prevention: PASS")

    print(
        "\nPrivacy Integration testing completed successfully!"
    )