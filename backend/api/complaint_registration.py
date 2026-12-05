from backend.api.dashboard_security import verify_dashboard_access


import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict, field_validator

from backend.api.security import verify_api_key
from backend.api.authorization import (
    ComplaintAuthorizationRequest,
    authorize_complaint
)
from backend.api.privacy import sanitize_text
from backend.database.investigation_repository import (
    get_investigation_result
)
from backend.database.investigation_job_repository import (
    get_investigation_job
)
from backend.agents.complaint_registration_agent import (
    register_complaint
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/complaints",
    tags=["Complaints"],
    dependencies=[Depends(verify_dashboard_access)]
)


class ComplaintRegistrationRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(
        min_length=1,
        max_length=100
    )

    customer_confirmed: bool = Field(
        default=False,
        strict=True
    )

    is_simulated: bool = Field(
        strict=True
    )

    @field_validator("call_id")
    @classmethod
    def validate_call_id(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Call ID is required.")

        return value


@router.post("/register")
def register_simulated_complaint(
    request: ComplaintRegistrationRequest
):

    if request.is_simulated is not True:
        raise HTTPException(
            status_code=403,
            detail="Only simulated complaints are supported."
        )

    if request.customer_confirmed is not True:
        raise HTTPException(
            status_code=403,
            detail="Explicit confirmation is required."
        )

    try:

        job = get_investigation_job(request.call_id)

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Investigation job not found."
            )

        if job["status"] != "Completed":
            raise HTTPException(
                status_code=409,
                detail="Investigation is not completed."
            )

        record = get_investigation_result(
            request.call_id
        )

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Investigation result not found."
            )

        if record["is_simulated"] != 1:
            raise HTTPException(
                status_code=403,
                detail="Invalid simulation status."
            )

        description = sanitize_text(
            record["incident_description"]
        )

        if not description.strip() or len(description) > 5000:
            raise HTTPException(
                status_code=422,
                detail="Invalid incident description."
            )

        authorization_request = ComplaintAuthorizationRequest(
            call_id=request.call_id,
            customer_confirmed=request.customer_confirmed,
            fraud_category=record["fraud_category"],
            incident_description=description,
            is_simulated=True
        )

        authorization = authorize_complaint(
            authorization_request,
            trusted_request=True
        )

        if not authorization.authorized:
            raise HTTPException(
                status_code=403,
                detail=authorization.reason
            )

        state = {
            "call_id": record["call_id"],
            "fraud_category": record["fraud_category"],
            "transaction_amount": record["transaction_amount"],
            "incident_description": description,
            "risk_level": record["risk_level"],
            "risk_reason": record["risk_reason"],
            "safety_guidance": record["safety_guidance"],
            "customer_confirmed": True
        }

        result = register_complaint(state)

        if (
            result.get("complaint_registered") is not True
            or not result.get("complaint_reference_id")
        ):
            raise HTTPException(
                status_code=503,
                detail="Complaint registration failed."
            )

        return {
            "status": "Registered",
            "call_id": record["call_id"],
            "complaint_registered": True,
            "complaint_reference_id": result[
                "complaint_reference_id"
            ],
            "fraud_category": record["fraud_category"],
            "transaction_amount": record["transaction_amount"],
            "risk_level": record["risk_level"],
            "is_simulated": True,
            "message": (
                "Simulated complaint registered successfully. "
                "No complaint has been submitted to a real bank."
            )
        }

    except HTTPException:
        raise

    except Exception:

        logger.error("Simulated complaint registration failed.")

        raise HTTPException(
            status_code=503,
            detail="Complaint registration service unavailable."
        )
