from typing import Optional

from pydantic import BaseModel, Field, field_validator


class InvestigationRequest(BaseModel):

    call_id: str = Field(
        ...,
        min_length=1,
        max_length=100
    )

    transcript: str = Field(
        ...,
        min_length=10,
        max_length=30000
    )

    @field_validator("call_id", "transcript")
    @classmethod
    def validate_text(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Value cannot be empty.")

        return value


class InvestigationResponse(BaseModel):

    call_id: str

    fraud_category: str = "Unknown"

    classification_reason: Optional[str] = None

    transaction_amount: Optional[float] = None

    transaction_time: Optional[str] = None

    incident_description: str = ""

    bank_contacted: Optional[bool] = None

    preferred_language: str = "Unknown"

    risk_level: str = "Unknown"

    risk_reason: Optional[str] = None

    safety_guidance: str = ""

    complaint_registered: bool = False

    complaint_reference_id: Optional[str] = None

    human_escalation_required: bool = False

    escalation_reason: Optional[str] = None

    callback_requested: bool = False

    final_response: str = ""

    error: Optional[str] = None

    is_simulated: bool = True


class HealthResponse(BaseModel):

    status: str

    service: str

    database: str

    version: str


if __name__ == "__main__":

    print("Testing FraudShield API schemas...\n")

    request = InvestigationRequest(
        call_id="API-TEST-001",
        transcript=(
            "Customer reported an unauthorized "
            "UPI transaction of INR 5000."
        )
    )

    print("Request validation:")

    print(request.model_dump_json(indent=4))

    response = InvestigationResponse(
        call_id=request.call_id,
        fraud_category="UPI Fraud",
        transaction_amount=5000.0,
        risk_level="High"
    )

    print("\nResponse validation:")

    print(response.model_dump_json(indent=4))

    print("\nAPI schemas validated successfully!")