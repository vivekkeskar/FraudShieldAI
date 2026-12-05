from typing import TypedDict, Optional


class FraudState(TypedDict, total=False):

    # Conversation input
    call_id: str
    transcript: str
    preferred_language: str
    defer_escalation_storage: bool

    # Incident details
    fraud_category: str
    classification_reason: str
    transaction_amount: Optional[float]
    transaction_time: Optional[str]
    incident_description: str
    bank_contacted: Optional[bool]

    # Risk assessment
    risk_level: str
    risk_reason: str

    # RAG guidance
    retrieved_context: list[str]
    safety_guidance: str

    # Complaint registration
    customer_confirmed: bool
    complaint_registered: bool
    complaint_reference_id: Optional[str]

    # Escalation
    human_escalation_required: bool
    escalation_reason: Optional[str]
    callback_requested: bool

    # Workflow output
    final_response: str
    error: Optional[str]