from uuid import uuid4

import pytest

from fastapi.testclient import TestClient

from backend.main import app
from backend.api.dashboard_security import verify_dashboard_access

from backend.database.connection import get_db_connection
from backend.database.call_repository import save_call_record

from backend.database.investigation_repository import (
    save_investigation_result,
    get_investigation_result,
    WorkerOwnershipError
)

from backend.database.investigation_job_repository import (
    initialize_job_table,
    enqueue_investigation,
    claim_investigation_job
)

from backend.services import investigation_service


@pytest.fixture
def call_id():

    initialize_job_table()

    value = f"DIRECT-OWNERSHIP-TEST-{uuid4().hex[:12]}"

    save_call_record(
        call_id=value,
        transcript="Synthetic unauthorized UPI payment."
    )

    yield value

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        for table in (
            "escalation_requests",
            "investigation_results",
            "investigation_jobs",
            "call_records"
        ):

            cursor.execute(
                f"DELETE FROM {table} WHERE call_id = %s",
                (value,)
            )

        connection.commit()

    finally:

        cursor.close()
        connection.close()


def sample_result(call_id):

    return {
        "status": "completed",
        "call_id": call_id,
        "fraud_category": "UPI Fraud",
        "transaction_amount": 5000.0,
        "incident_description": "Synthetic UPI fraud.",
        "risk_level": "High",
        "risk_reason": "Unauthorized payment.",
        "safety_guidance": "Contact the bank immediately.",
        "human_escalation_required": True,
        "escalation_reason": "Human review required.",
        "callback_requested": False,
        "final_response": "Simulated investigation completed.",
        "complaint_registered": False,
        "complaint_reference_id": None,
        "error": None,
        "is_simulated": True
    }


def test_queued_result_requires_token(call_id):

    enqueue_investigation(call_id)

    with pytest.raises(WorkerOwnershipError):

        save_investigation_result(
            sample_result(call_id)
        )

    assert get_investigation_result(call_id) is None


def test_processing_result_requires_token(call_id):

    enqueue_investigation(call_id)
    claim_investigation_job(call_id)

    with pytest.raises(WorkerOwnershipError):

        save_investigation_result(
            sample_result(call_id)
        )

    assert get_investigation_result(call_id) is None


def test_valid_worker_can_save(call_id):

    enqueue_investigation(call_id)

    job = claim_investigation_job(call_id)

    result = save_investigation_result(
        sample_result(call_id),
        worker_token=job["worker_token"]
    )

    assert result["saved"] is True


def test_unqueued_result_allowed(call_id):

    result = save_investigation_result(
        sample_result(call_id)
    )

    assert result["saved"] is True


def test_service_blocks_queued_call(call_id, monkeypatch):

    enqueue_investigation(call_id)

    def forbidden_workflow(*args, **kwargs):

        pytest.fail("Unauthorized workflow execution.")

    monkeypatch.setattr(
        investigation_service,
        "investigate_incident",
        forbidden_workflow
    )

    result = investigation_service.run_call_investigation(
        call_id
    )

    assert result["status"] == "conflict"
    assert result["result_saved"] is False


def test_direct_api_returns_conflict(call_id, monkeypatch):

    enqueue_investigation(call_id)

    def forbidden_workflow(*args, **kwargs):

        pytest.fail("Unauthorized API workflow execution.")

    monkeypatch.setattr(
        "backend.main.investigate_incident",
        forbidden_workflow
    )

    app.dependency_overrides[verify_dashboard_access] = lambda: {"role": "Service"}

    try:

        with TestClient(app) as client:

            response = client.post(
                "/api/investigate",
                json={
                    "call_id": call_id,
                    "transcript": "Synthetic unauthorized UPI payment."
                }
            )

        assert response.status_code == 409

    finally:

        app.dependency_overrides.pop(
            verify_dashboard_access, None
        )
