from uuid import uuid4
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor

import pytest

from fastapi import HTTPException

from backend.api.retell_webhook import (
    process_event_with_deduplication
)

from backend.database.connection import get_db_connection

from backend.database.call_repository import get_call_record

from backend.database.webhook_repository import get_event

from backend.database.investigation_job_repository import (
    initialize_job_table,
    get_investigation_job,
    claim_investigation_job
)


@pytest.fixture
def call_id():

    initialize_job_table()

    value = f"WEBHOOK-CONCURRENT-TEST-{uuid4().hex[:12]}"

    yield value

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        for table in (
            "escalation_requests",
            "investigation_results",
            "investigation_jobs",
            "webhook_events",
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


def make_payload(call_id, event, transcript=""):

    return {
        "event": event,
        "call": {
            "call_id": call_id,
            "transcript": transcript
        }
    }


def test_analyzed_before_ended(call_id):

    original = "Customer reported UPI fraud of 5000 rupees."

    process_event_with_deduplication(
        make_payload(call_id, "call_analyzed", original)
    )

    original_job = get_investigation_job(call_id)

    result = process_event_with_deduplication(
        make_payload(
            call_id,
            "call_ended",
            "Different transaction of 9000 rupees."
        )
    )

    record = get_call_record(call_id)

    assert record["sanitized_transcript"] == original
    assert result["transcript_preserved"] is True

    assert get_investigation_job(call_id)["id"] == (
        original_job["id"]
    )


def test_analyzed_without_transcript(call_id):

    process_event_with_deduplication(
        make_payload(call_id, "call_analyzed")
    )

    assert get_investigation_job(call_id) is None

    process_event_with_deduplication(
        make_payload(
            call_id,
            "call_ended",
            "Customer reported card fraud."
        )
    )

    assert get_investigation_job(call_id) is not None


def test_processing_transcript_protected(call_id):

    original = "Customer reported phishing fraud."

    process_event_with_deduplication(
        make_payload(call_id, "call_ended", original)
    )

    job = claim_investigation_job(call_id)

    assert job is not None

    process_event_with_deduplication(
        make_payload(
            call_id,
            "call_analyzed",
            "Different fraud information."
        )
    )

    record = get_call_record(call_id)

    assert record["sanitized_transcript"] == original

    assert get_investigation_job(call_id)["status"] == (
        "Processing"
    )


def test_late_metadata_update(call_id):

    original = "Customer reported unauthorized payment."

    process_event_with_deduplication(
        make_payload(call_id, "call_ended", original)
    )

    payload = make_payload(
        call_id,
        "call_analyzed",
        "Different transcript."
    )

    payload["call"]["call_analysis"] = {
        "call_summary": "Unauthorized payment reported.",
        "user_sentiment": "Neutral",
        "call_successful": True,
        "custom_analysis_data": {
            "preferred_language": "English"
        }
    }

    process_event_with_deduplication(payload)

    record = get_call_record(call_id)

    assert record["sanitized_transcript"] == original
    assert record["preferred_language"] == "English"
    assert record["user_sentiment"] == "Neutral"
    assert record["call_summary"] == (
        "Unauthorized payment reported."
    )


def test_concurrent_duplicate_events(call_id):

    barrier = Barrier(5)

    payload = make_payload(
        call_id,
        "call_ended",
        "Customer reported UPI fraud."
    )

    def submit():

        barrier.wait(timeout=15)

        try:

            return process_event_with_deduplication(
                payload
            )["status"]

        except HTTPException as exc:

            assert exc.status_code == 503

            return "processing"

    with ThreadPoolExecutor(max_workers=5) as pool:

        futures = [
            pool.submit(submit)
            for _ in range(5)
        ]

        results = [
            future.result(timeout=30)
            for future in futures
        ]

    assert results.count("validated") == 1

    assert all(
        status in ("validated", "duplicate", "processing")
        for status in results
    )

    assert get_investigation_job(call_id) is not None

    event = get_event(call_id, "call_ended")

    assert event["processing_status"] == "Completed"
    assert event["attempt_count"] == 1


def test_concurrent_different_events(call_id):

    barrier = Barrier(2)

    transcripts = [
        "Customer reported UPI fraud.",
        "Customer reported card fraud."
    ]

    def submit(event, transcript):

        barrier.wait(timeout=15)

        return process_event_with_deduplication(
            make_payload(call_id, event, transcript)
        )

    with ThreadPoolExecutor(max_workers=2) as pool:

        first = pool.submit(
            submit, "call_ended", transcripts[0]
        )

        second = pool.submit(
            submit, "call_analyzed", transcripts[1]
        )

        results = [
            first.result(timeout=30),
            second.result(timeout=30)
        ]

    assert all(
        result["processing_status"] == "Completed"
        for result in results
    )

    assert sum(
        result["transcript_preserved"]
        for result in results
    ) == 1

    record = get_call_record(call_id)

    assert record["sanitized_transcript"] in transcripts

    job = get_investigation_job(call_id)

    assert job["status"] == "Pending"
    assert job["attempt_count"] == 0

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM investigation_jobs
            WHERE call_id = %s
            """,
            (call_id,)
        )

        assert cursor.fetchone()[0] == 1

    finally:

        cursor.close()
        connection.close()
