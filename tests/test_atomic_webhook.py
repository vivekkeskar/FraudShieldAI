from uuid import uuid4

import pytest

from backend.api import retell_webhook as webhook

from backend.database.connection import get_db_connection

from backend.database.call_repository import get_call_record

from backend.database.webhook_repository import get_event

from backend.database.investigation_job_repository import (
    initialize_job_table,
    get_investigation_job
)


@pytest.fixture
def call_id():

    initialize_job_table()

    value = f"ATOMIC-WEBHOOK-TEST-{uuid4().hex[:12]}"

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


def make_payload(
    call_id,
    event="call_ended",
    transcript=""
):

    return {
        "event": event,
        "call": {
            "call_id": call_id,
            "transcript": transcript
        }
    }


def test_call_started_no_job(call_id):

    result = webhook.process_event_with_deduplication(
        make_payload(call_id, "call_started")
    )

    assert result["processing_status"] == "Completed"
    assert result["investigation_queued"] is False
    assert get_call_record(call_id) is not None
    assert get_investigation_job(call_id) is None


def test_automatic_job_creation(call_id):

    result = webhook.process_event_with_deduplication(
        make_payload(
            call_id,
            transcript="Unauthorized UPI transaction of 5000 rupees."
        )
    )

    assert result["investigation_queued"] is True

    job = get_investigation_job(call_id)

    assert job["status"] == "Pending"
    assert job["attempt_count"] == 0

    event = get_event(call_id, "call_ended")

    assert event["processing_status"] == "Completed"


def test_empty_transcript_no_job(call_id):

    result = webhook.process_event_with_deduplication(
        make_payload(call_id)
    )

    assert result["investigation_queued"] is False
    assert get_investigation_job(call_id) is None


def test_duplicate_event_no_duplicate_job(call_id):

    payload = make_payload(
        call_id,
        transcript="Customer reported UPI fraud."
    )

    webhook.process_event_with_deduplication(payload)

    original_job = get_investigation_job(call_id)

    result = webhook.process_event_with_deduplication(
        payload
    )

    assert result["status"] == "duplicate"

    current_job = get_investigation_job(call_id)

    assert current_job["id"] == original_job["id"]
    assert current_job["attempt_count"] == 0


def test_multiple_events_single_job(call_id):

    webhook.process_event_with_deduplication(
        make_payload(
            call_id,
            "call_ended",
            "Customer reported card fraud."
        )
    )

    original_job = get_investigation_job(call_id)

    webhook.process_event_with_deduplication(
        make_payload(call_id, "call_analyzed")
    )

    current_job = get_investigation_job(call_id)

    assert current_job["id"] == original_job["id"]


def test_delayed_transcript_creates_job(call_id):

    webhook.process_event_with_deduplication(
        make_payload(call_id, "call_ended")
    )

    assert get_investigation_job(call_id) is None

    result = webhook.process_event_with_deduplication(
        make_payload(
            call_id,
            "call_analyzed",
            "Customer reported unauthorized UPI payment."
        )
    )

    assert result["investigation_queued"] is True
    assert get_investigation_job(call_id) is not None


def test_late_call_started_preserves_transcript(call_id):

    transcript = "Customer reported phishing fraud."

    webhook.process_event_with_deduplication(
        make_payload(
            call_id,
            "call_ended",
            transcript
        )
    )

    webhook.process_event_with_deduplication(
        make_payload(call_id, "call_started")
    )

    record = get_call_record(call_id)

    assert record["sanitized_transcript"] == transcript


def test_atomic_transaction_rollback(call_id, monkeypatch):

    original_connection = webhook.get_db_connection

    class FailingCursor:

        def __init__(self, cursor):
            self.cursor = cursor

        def execute(self, query, *args, **kwargs):

            if "UPDATE webhook_events" in query:
                raise RuntimeError("Simulated completion failure.")

            return self.cursor.execute(
                query, *args, **kwargs
            )

        def __getattr__(self, name):
            return getattr(self.cursor, name)

    class FailingConnection:

        def __init__(self):
            self.connection = original_connection()

        def cursor(self, *args, **kwargs):

            return FailingCursor(
                self.connection.cursor(*args, **kwargs)
            )

        def __getattr__(self, name):
            return getattr(self.connection, name)

    payload = make_payload(
        call_id,
        transcript="Synthetic UPI fraud incident."
    )

    with monkeypatch.context() as patch:

        patch.setattr(
            webhook,
            "get_db_connection",
            FailingConnection
        )

        with pytest.raises(RuntimeError):

            webhook.process_event_with_deduplication(
                payload
            )

    assert get_call_record(call_id) is None
    assert get_investigation_job(call_id) is None

    event = get_event(call_id, "call_ended")

    assert event["processing_status"] == "Failed"

    result = webhook.process_event_with_deduplication(
        payload
    )

    assert result["processing_status"] == "Completed"
    assert result["attempt_count"] == 2
    assert result["investigation_queued"] is True
