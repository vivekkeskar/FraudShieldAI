from uuid import uuid4

import pytest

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
    claim_investigation_job,
    WORKER_LEASE_SECONDS
)

from backend.workflow.graph import escalation_node


@pytest.fixture
def call_id():

    initialize_job_table()

    identifier = f"ESCALATION-TEST-{uuid4().hex[:12]}"

    save_call_record(call_id=identifier)
    enqueue_investigation(identifier)

    yield identifier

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
                (identifier,)
            )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def get_escalations(call_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT *
            FROM escalation_requests
            WHERE call_id = %s
            """,
            (call_id,)
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def sample_result(call_id):

    return {
        "status": "completed",
        "call_id": call_id,
        "fraud_category": "UPI Fraud",
        "transaction_amount": 5000,
        "incident_description": "Synthetic fraud test.",
        "risk_level": "High",
        "human_escalation_required": True,
        "escalation_reason": "High-risk incident.",
        "callback_requested": False,
        "complaint_registered": False,
        "complaint_reference_id": None,
        "error": None,
        "is_simulated": True
    }


def test_deferred_escalation(call_id):

    result = escalation_node({
        "call_id": call_id,
        "risk_level": "High",
        "defer_escalation_storage": True
    })

    assert result["human_escalation_required"] is True
    assert result["error"] is None
    assert get_escalations(call_id) == []


def test_valid_worker_escalation(call_id):

    job = claim_investigation_job(call_id)

    save_investigation_result(
        sample_result(call_id),
        worker_token=job["worker_token"]
    )

    assert get_investigation_result(call_id) is not None

    records = get_escalations(call_id)

    assert len(records) == 1
    assert records[0]["status"] == "Pending"
    assert records[0]["risk_level"] == "High"


def test_invalid_worker_escalation(call_id):

    claim_investigation_job(call_id)

    with pytest.raises(WorkerOwnershipError):

        save_investigation_result(
            sample_result(call_id),
            worker_token="invalid-token"
        )

    assert get_escalations(call_id) == []
    assert get_investigation_result(call_id) is None


def test_expired_worker_escalation(call_id):

    job = claim_investigation_job(call_id)

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            UPDATE investigation_jobs
            SET updated_at =
                TIMESTAMPADD(SECOND, -%s, NOW())
            WHERE call_id = %s
            """,
            (WORKER_LEASE_SECONDS + 1, call_id)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    with pytest.raises(WorkerOwnershipError):

        save_investigation_result(
            sample_result(call_id),
            worker_token=job["worker_token"]
        )

    assert get_escalations(call_id) == []
    assert get_investigation_result(call_id) is None


def test_duplicate_escalation_protection(call_id):

    job = claim_investigation_job(call_id)

    for _ in range(2):

        save_investigation_result(
            sample_result(call_id),
            worker_token=job["worker_token"]
        )

    assert len(get_escalations(call_id)) == 1


def test_low_risk_no_escalation(call_id):

    job = claim_investigation_job(call_id)

    result = sample_result(call_id)

    result["risk_level"] = "Low"
    result["human_escalation_required"] = False
    result["escalation_reason"] = None

    save_investigation_result(
        result,
        worker_token=job["worker_token"]
    )

    assert get_investigation_result(call_id) is not None
    assert get_escalations(call_id) == []


def test_transaction_rollback(call_id, monkeypatch):

    import backend.database.investigation_repository as repo

    job = claim_investigation_job(call_id)

    original_connect = repo.get_db_connection

    class FailingCursor:

        def __init__(self, cursor):
            self.cursor = cursor

        def execute(self, sql, *args, **kwargs):

            if "INSERT INTO escalation_requests" in sql:
                raise RuntimeError("Synthetic escalation failure")

            return self.cursor.execute(sql, *args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.cursor, name)

    class FailingConnection:

        def __init__(self):
            self.connection = original_connect()

        def cursor(self, *args, **kwargs):
            return FailingCursor(
                self.connection.cursor(*args, **kwargs)
            )

        def __getattr__(self, name):
            return getattr(self.connection, name)

    with monkeypatch.context() as patch:

        patch.setattr(
            repo,
            "get_db_connection",
            FailingConnection
        )

        with pytest.raises(RuntimeError):

            save_investigation_result(
                sample_result(call_id),
                worker_token=job["worker_token"]
            )

    assert get_investigation_result(call_id) is None
    assert get_escalations(call_id) == []
