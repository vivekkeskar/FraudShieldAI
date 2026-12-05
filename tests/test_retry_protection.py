from uuid import uuid4

import pytest

from backend.database.connection import get_db_connection

from backend.database.call_repository import (
    save_call_record
)

from backend.database.investigation_job_repository import (
    initialize_job_table,
    enqueue_investigation,
    claim_investigation_job,
    get_investigation_job,
    mark_job_failed,
    mark_job_completed,
    RETRY_DELAY_SECONDS,
    MAX_ATTEMPTS
)

from backend.database.job_recovery import (
    recover_stale_jobs
)


@pytest.fixture
def call_id():

    initialize_job_table()

    identifier = f"RETRY-TEST-{uuid4().hex[:12]}"

    save_call_record(call_id=identifier)
    enqueue_investigation(identifier)

    yield identifier

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM investigation_jobs WHERE call_id = %s",
            (identifier,)
        )

        cursor.execute(
            "DELETE FROM call_records WHERE call_id = %s",
            (identifier,)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def age_job(call_id, seconds):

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
            (seconds, call_id)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def test_pending_job_claimed_immediately(call_id):

    job = claim_investigation_job(
        call_id,
        retry_delay_seconds=RETRY_DELAY_SECONDS
    )

    assert job is not None
    assert job["attempt_count"] == 1


def test_failed_job_retry_delay(call_id):

    job = claim_investigation_job(call_id)

    assert mark_job_failed(
        call_id,
        job["worker_token"]
    )

    assert claim_investigation_job(
        call_id,
        retry_delay_seconds=RETRY_DELAY_SECONDS
    ) is None


def test_retry_after_delay(call_id):

    job = claim_investigation_job(call_id)

    assert mark_job_failed(
        call_id,
        job["worker_token"]
    )

    age_job(call_id, 31)

    retry = claim_investigation_job(
        call_id,
        retry_delay_seconds=RETRY_DELAY_SECONDS
    )

    assert retry is not None
    assert retry["attempt_count"] == 2
    assert retry["worker_token"] != job["worker_token"]


def test_expired_worker_cannot_mark_failed(call_id):

    job = claim_investigation_job(call_id)

    age_job(call_id, 301)

    assert not mark_job_failed(
        call_id,
        job["worker_token"]
    )

    assert get_investigation_job(
        call_id
    )["status"] == "Processing"


def test_expired_job_recovery(call_id):

    claim_investigation_job(call_id)

    age_job(call_id, 301)

    result = recover_stale_jobs(call_id=call_id)

    assert result["recovered_jobs"] == 1

    assert get_investigation_job(
        call_id
    )["status"] == "Failed"


def test_maximum_attempt_limit(call_id):

    for attempt in range(MAX_ATTEMPTS):

        job = claim_investigation_job(
            call_id,
            retry_delay_seconds=RETRY_DELAY_SECONDS
        )

        assert job is not None
        assert job["attempt_count"] == attempt + 1

        assert mark_job_failed(
            call_id,
            job["worker_token"]
        )

        age_job(call_id, 31)

    assert claim_investigation_job(
        call_id,
        retry_delay_seconds=RETRY_DELAY_SECONDS
    ) is None


def test_invalid_retry_delay(call_id):

    with pytest.raises(ValueError):

        claim_investigation_job(
            call_id,
            retry_delay_seconds=-1
        )
