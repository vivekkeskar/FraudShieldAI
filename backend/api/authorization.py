from typing import Literal

from pydantic import BaseModel, Field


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


class ComplaintAuthorizationRequest(BaseModel):

    call_id: str = Field(
        ...,
        min_length=1,
        max_length=100
    )

    customer_confirmed: bool = Field(
        default=False,
        strict=True
    )

    fraud_category: str

    incident_description: str = Field(
        ...,
        min_length=1,
        max_length=5000
    )

    is_simulated: bool = Field(
        default=True,
        strict=True
    )


class AuthorizationResult(BaseModel):

    authorized: bool

    status: Literal["APPROVED", "REJECTED"]

    reason: str


def reject_authorization(
    reason: str
) -> AuthorizationResult:

    return AuthorizationResult(
        authorized=False,
        status="REJECTED",
        reason=reason
    )


def authorize_complaint(
    request: ComplaintAuthorizationRequest,
    *,
    trusted_request: bool = False
) -> AuthorizationResult:

    if trusted_request is not True:

        return reject_authorization(
            "Request source is not authorized."
        )

    if request.is_simulated is not True:

        return reject_authorization(
            "Only simulated complaints are supported."
        )

    if not request.call_id.strip():

        return reject_authorization(
            "A valid call ID is required."
        )

    if request.customer_confirmed is not True:

        return reject_authorization(
            "Explicit customer confirmation is required."
        )

    if request.fraud_category not in VALID_FRAUD_CATEGORIES:

        return reject_authorization(
            "A valid fraud category is required."
        )

    if not request.incident_description.strip():

        return reject_authorization(
            "Incident description is required."
        )

    return AuthorizationResult(
        authorized=True,
        status="APPROVED",
        reason="Simulated complaint authorization approved."
    )


def test_complaint_authorization():

    print(
        "Testing FraudShield Complaint Authorization...\n"
    )

    valid_request = ComplaintAuthorizationRequest(
        call_id="AUTH-TEST-001",
        customer_confirmed=True,
        fraud_category="UPI Fraud",
        incident_description=(
            "Customer reported an unauthorized "
            "UPI transaction of 5000 rupees."
        ),
        is_simulated=True
    )

    result = authorize_complaint(
        valid_request,
        trusted_request=True
    )

    assert result.authorized is True
    assert result.status == "APPROVED"

    print("Valid complaint authorization: PASS")

    result = authorize_complaint(valid_request)

    assert result.authorized is False

    print("Untrusted request rejection: PASS")

    unconfirmed_request = valid_request.model_copy(
        update={"customer_confirmed": False}
    )

    result = authorize_complaint(
        unconfirmed_request,
        trusted_request=True
    )

    assert result.authorized is False

    print("Missing customer confirmation rejection: PASS")

    unknown_category_request = valid_request.model_copy(
        update={"fraud_category": "Unknown"}
    )

    result = authorize_complaint(
        unknown_category_request,
        trusted_request=True
    )

    assert result.authorized is False

    print("Unknown fraud category rejection: PASS")

    invalid_category_request = valid_request.model_copy(
        update={"fraud_category": "Invalid Category"}
    )

    result = authorize_complaint(
        invalid_category_request,
        trusted_request=True
    )

    assert result.authorized is False

    print("Invalid fraud category rejection: PASS")

    empty_call_request = valid_request.model_copy(
        update={"call_id": " "}
    )

    result = authorize_complaint(
        empty_call_request,
        trusted_request=True
    )

    assert result.authorized is False

    print("Invalid call ID rejection: PASS")

    empty_description_request = valid_request.model_copy(
        update={"incident_description": " "}
    )

    result = authorize_complaint(
        empty_description_request,
        trusted_request=True
    )

    assert result.authorized is False

    print("Empty incident description rejection: PASS")

    real_complaint_request = valid_request.model_copy(
        update={"is_simulated": False}
    )

    result = authorize_complaint(
        real_complaint_request,
        trusted_request=True
    )

    assert result.authorized is False

    print("Real banking complaint rejection: PASS")

    print(
        "\nComplaint Authorization testing "
        "completed successfully!"
    )


if __name__ == "__main__":

    test_complaint_authorization()