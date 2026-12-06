import os

from backend.services.worker_lifecycle import lifespan

from backend.api.dashboard_security import verify_dashboard_access

from backend.api.auth import router as auth_router

from backend.api.dashboard_data import router as dashboard_data_router

from backend.api.evaluation import router as evaluation_router

from backend.api.complaint_registration import (
    router as complaint_registration_router
)

import logging

from fastapi import FastAPI, HTTPException, Depends
from fastapi.encoders import jsonable_encoder

from backend.api.schemas import (
    InvestigationRequest,
    InvestigationResponse,
    HealthResponse
)

from backend.api.security import verify_api_key

from backend.api.retell_webhook import (
    router as retell_webhook_router
)

from backend.database.connection import get_db_connection
from backend.workflow.graph import investigate_incident

from backend.database.investigation_job_repository import (
    get_investigation_job
)


logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

API_VERSION = "1.0.0"


app = FastAPI(
    lifespan=lifespan,
    title="FraudShield Voice AI",
    description=(
        "Intelligent multi-agent system for simulated "
        "banking fraud reporting and assistance."
    ),
    version=API_VERSION
)


app.include_router(retell_webhook_router)
app.include_router(evaluation_router)
app.include_router(auth_router)
app.include_router(dashboard_data_router)
app.include_router(complaint_registration_router)


def fetch_records(query, params=()):

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)

        return cursor.fetchall()

    except Exception:

        logger.error("Database operation failed.")

        raise HTTPException(
            status_code=503,
            detail="Database service unavailable."
        )

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


@app.get("/", tags=["General"])
def root():

    return {
        "service": "FraudShield Voice AI",
        "version": API_VERSION,
        "status": "running",
        "description": (
            "AI-powered banking fraud assistance system"
        ),
        "documentation": "/docs",
        "is_simulated": True
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["General"]
)
def health_check():

    worker_enabled = (
        os.getenv(
            "ENABLE_BACKGROUND_WORKER", "false"
        ).lower() == "true"
    )

    if worker_enabled:
        worker = getattr(
            app.state,
            "investigation_worker",
            None
        )

        if worker is None or not worker.is_alive():
            raise HTTPException(
                status_code=503,
                detail="Investigation worker unavailable."
            )

    fetch_records("SELECT 1 AS healthy")

    return HealthResponse(
        status="healthy",
        service="FraudShield Voice AI",
        database="connected",
        version=API_VERSION
    )


@app.post(
    "/api/investigate",
    response_model=InvestigationResponse,
    dependencies=[Depends(verify_dashboard_access)],
    tags=["Investigation"]
)
def investigate(request: InvestigationRequest):

    try:

        job = get_investigation_job(request.call_id)

        if job is not None:
            raise HTTPException(
                status_code=409,
                detail="Investigation is managed by the job queue."
            )

        result = investigate_incident(
            transcript=request.transcript,
            call_id=request.call_id,
            registration_authorized=False,
            defer_escalation_storage=True
        )

        return InvestigationResponse.model_validate(result)

    except HTTPException:
        raise

    except Exception:

        logger.error("Incident investigation failed.")

        raise HTTPException(
            status_code=500,
            detail="Incident investigation failed."
        )


@app.get(
    "/api/complaints",
    dependencies=[Depends(verify_dashboard_access)],
    tags=["Complaints"]
)
def get_complaints():

    complaints = fetch_records(
        """
        SELECT
            complaint_reference_id,
            call_id,
            fraud_category,
            transaction_amount,
            transaction_time,
            risk_level,
            status,
            is_simulated,
            created_at
        FROM fraud_complaints
        ORDER BY created_at DESC, id DESC
        LIMIT 100
        """
    )

    return jsonable_encoder({
        "returned_count": len(complaints),
        "complaints": complaints
    })


@app.get(
    "/api/complaints/{reference_id}",
    dependencies=[Depends(verify_dashboard_access)],
    tags=["Complaints"]
)
def get_complaint(reference_id: str):

    complaints = fetch_records(
        """
        SELECT *
        FROM fraud_complaints
        WHERE complaint_reference_id = %s
        """,
        (reference_id,)
    )

    if not complaints:

        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    return jsonable_encoder(complaints[0])


@app.get(
    "/api/escalations",
    dependencies=[Depends(verify_dashboard_access)],
    tags=["Escalations"]
)
def get_escalations():

    escalations = fetch_records(
        """
        SELECT *
        FROM escalation_requests
        ORDER BY created_at DESC, id DESC
        LIMIT 100
        """
    )

    return jsonable_encoder({
        "returned_count": len(escalations),
        "escalations": escalations
    })


@app.get(
    "/api/dashboard/stats",
    dependencies=[Depends(verify_dashboard_access)],
    tags=["Dashboard"]
)
def dashboard_stats():

    complaints = fetch_records(
        """
        SELECT COUNT(*) AS total
        FROM fraud_complaints
        """
    )

    calls = fetch_records(
        """
        SELECT COUNT(*) AS total
        FROM call_records
        """
    )

    escalations = fetch_records(
        """
        SELECT COUNT(*) AS total
        FROM escalation_requests
        """
    )

    pending = fetch_records(
        """
        SELECT COUNT(*) AS total
        FROM escalation_requests
        WHERE status = 'Pending'
        """
    )

    high_risk = fetch_records(
        """
        SELECT COUNT(*) AS total
        FROM fraud_complaints
        WHERE risk_level IN ('High', 'Critical')
        """
    )

    fraud_categories = fetch_records(
        """
        SELECT fraud_category, COUNT(*) AS total
        FROM fraud_complaints
        GROUP BY fraud_category
        ORDER BY total DESC
        """
    )

    risk_distribution = fetch_records(
        """
        SELECT risk_level, COUNT(*) AS total
        FROM fraud_complaints
        GROUP BY risk_level
        ORDER BY total DESC
        """
    )

    return {
        "total_complaints": complaints[0]["total"],
        "total_call_records": calls[0]["total"],
        "total_escalations": escalations[0]["total"],
        "pending_escalations": pending[0]["total"],
        "high_risk_complaints": high_risk[0]["total"],
        "fraud_categories": fraud_categories,
        "risk_distribution": risk_distribution,
        "is_simulated": True
    }

from backend.api.user_management import router as users_router

app.include_router(users_router)
