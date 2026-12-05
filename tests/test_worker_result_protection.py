from uuid import uuid4

import pytest

from backend.database.connection import get_db_connection

from backend.database.call_repository import (
    save_call_record
)

from backend.database.investigation_repository import (
    save_investigation_result,
    get_investigation_result,
    WorkerOwnershipError
)

from backend.database.investigation_job_repository import (
    initialize_job_table,
    enqueue_investigation,
    claim_investigation_job,
    mark_job_failed,
    mark_job_completed,
    WORKER_LEASE_SECONDS
)

from backend.database.job_recovery import (
    recover_stale_jobs
)


@pytest.fixture
def call_id():

    initialize_job_table()

    identifier = f"OWNERSHIP-TEST-{uuid4().hex[:12]}"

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


def sample_result(call_id):

    return {
        "status": "completed",
        "call_id": call_id,
        "fraud_category": "UPI Fraud",
        "transaction_amount": 5000,
        "incident_description": "Synthetic UPI fraud test.",
        "risk_level": "High",
        "risk_reason": "Unauthorized transaction.",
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


def expire_job(call_id):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            UPDATE investigation_jobs
            SET updated_at =
                TIMESTAMPADD(SECOND, -%s, NOW())
            WHERE call_id = %s
              AND status = 'Processing'
            """,
            (WORKER_LEASE_SECONDS + 1, call_id)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def test_valid_worker_can_save_result(call_id):

    job = claim_investigation_job(call_id)

    result = save_investigation_result(
        sample_result(call_id),
        worker_token=job["worker_token"]
    )

    assert result["saved"] is True
    assert get_investigation_result(call_id) is not None


def test_invalid_worker_cannot_save_result(call_id):

    claim_investigation_job(call_id)

    with pytest.raises(WorkerOwnershipError):
        save_investigation_result(
            sample_result(call_id),
            worker_token="invalid-token"
        )

    assert get_investigation_result(call_id) is None


def test_expired_worker_cannot_save_result(call_id):

    job = claim_investigation_job(call_id)

    expire_job(call_id)

    with pytest.raises(WorkerOwnershipError):
        save_investigation_result(
            sample_result(call_id),
            worker_token=job["worker_token"]
        )

    assert get_investigation_result(call_id) is None


def test_recovered_worker_token_rejected(call_id):

    old_job = claim_investigation_job(call_id)

    expire_job(call_id)

    recovery = recover_stale_jobs(call_id=call_id)

    assert recovery["recovered_jobs"] == 1

    new_job = claim_investigation_job(call_id)

    assert new_job is not None
    assert new_job["worker_token"] != old_job["worker_token"]

    with pytest.raises(WorkerOwnershipError):
        save_investigation_result(
            sample_result(call_id),
            worker_token=old_job["worker_token"]
        )

    assert get_investigation_result(call_id) is None

    result = save_investigation_result(
        sample_result(call_id),
        worker_token=new_job["worker_token"]
    )

    assert result["saved"] is True


def test_failed_worker_cannot_save_result(call_id):

    job = claim_investigation_job(call_id)

    assert mark_job_failed(
        call_id,
        job["worker_token"]
    )

    with pytest.raises(WorkerOwnershipError):
        save_investigation_result(
            sample_result(call_id),
            worker_token=job["worker_token"]
        )

    assert get_investigation_result(call_id) is None


def test_completed_worker_cannot_write_again(call_id):

    job = claim_investigation_job(call_id)

    save_investigation_result(
        sample_result(call_id),
        worker_token=job["worker_token"]
    )

    assert mark_job_completed(
        call_id,
        job["worker_token"]
    )

    duplicate = sample_result(call_id)
    duplicate["transaction_amount"] = 9000

    with pytest.raises(WorkerOwnershipError):
        save_investigation_result(
            duplicate,
            worker_token=job["worker_token"]
        )

    record = get_investigation_result(call_id)

    assert float(record["transaction_amount"]) == 5000


def test_invalid_empty_worker_token(call_id):

    with pytest.raises(ValueError):
        save_investigation_result(
            sample_result(call_id),
            worker_token=""
        )

    assert get_investigation_result(call_id) is None
