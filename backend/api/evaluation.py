from backend.api.dashboard_security import verify_dashboard_access

import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder

from backend.api.security import verify_api_key
from backend.database.call_repository import get_call_record
from backend.database.investigation_job_repository import (
    get_investigation_job
)
from backend.database.evaluation_repository import (
    save_evaluation_result,
    get_latest_evaluation
)
from backend.evaluation.conversation_evaluator import (
    evaluate_conversation
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/evaluations",
    tags=["Evaluations"],
    dependencies=[Depends(verify_dashboard_access)]
)


def validate_call_id(call_id: str):

    if not call_id.strip() or len(call_id) > 100:
        raise HTTPException(
            status_code=422,
            detail="Invalid call ID."
        )


@router.post("/{call_id}")
def create_evaluation(call_id: str):

    validate_call_id(call_id)

    try:
        record = get_call_record(call_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Call record not found."
            )

        job = get_investigation_job(call_id)

        if job is None or job["status"] != "Completed":
            raise HTTPException(
                status_code=409,
                detail="Call investigation is not completed."
            )

        transcript = record["sanitized_transcript"]

        if not transcript or not transcript.strip():
            raise HTTPException(
                status_code=422,
                detail="Call transcript is unavailable."
            )

        if len(transcript) > 30000:
            raise HTTPException(
                status_code=422,
                detail="Transcript exceeds supported length."
            )

        evaluation = evaluate_conversation(transcript)

        saved = save_evaluation_result(
            call_id,
            evaluation
        )

        return {
            "status": "completed",
            "evaluation_id": saved["evaluation_id"],
            "call_id": call_id,
            "evaluation": evaluation,
            "is_simulated": True
        }

    except HTTPException:
        raise

    except Exception:
        logger.error("Conversation evaluation failed.")

        raise HTTPException(
            status_code=503,
            detail="Evaluation service unavailable."
        )


@router.get("/{call_id}")
def retrieve_evaluation(call_id: str):

    validate_call_id(call_id)

    try:
        result = get_latest_evaluation(call_id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Evaluation result not found."
            )

        return jsonable_encoder(result)

    except HTTPException:
        raise

    except Exception:
        logger.error("Evaluation retrieval failed.")

        raise HTTPException(
            status_code=503,
            detail="Evaluation retrieval unavailable."
        )
