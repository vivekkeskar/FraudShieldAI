from uuid import uuid4

import pytest

from backend.database.connection import get_db_connection

from backend.database.webhook_repository import (
    WEBHOOK_LEASE_SECONDS,
    MAX_ATTEMPTS,
    claim_webhook_event,
    mark_event_completed,
    mark_event_failed,
    get_event
)


EVENT = "call_ended"


@pytest.fixture
def call_id():

    value = f"WEBHOOK-RECOVERY-TEST-{uuid4().hex[:12]}"

    yield value

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            "DELETE FROM webhook_events WHERE call_id = %s",
            (value,)
        )

        connection.commit()

    finally:

        cursor.close()
        connection.close()


def expire_event(call_id):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            UPDATE webhook_events
            SET updated_at =
                TIMESTAMPADD(SECOND, -%s, NOW())
            WHERE call_id = %s
              AND event_type = %s
            """,
            (
                WEBHOOK_LEASE_SECONDS + 1,
                call_id,
                EVENT
            )
        )

        connection.commit()

    finally:

        cursor.close()
        connection.close()


def test_active_event_protected(call_id):

    first = claim_webhook_event(call_id, EVENT)

    assert first["accepted"] is True

    duplicate = claim_webhook_event(call_id, EVENT)

    assert duplicate["accepted"] is False
    assert duplicate["status"] == "Processing"


def test_expired_event_reclaimed(call_id):

    claim_webhook_event(call_id, EVENT)

    expire_event(call_id)

    retry = claim_webhook_event(call_id, EVENT)

    assert retry["accepted"] is True
    assert retry["attempt_count"] == 2


def test_expired_attempt_cannot_complete(call_id):

    claim_webhook_event(call_id, EVENT)

    expire_event(call_id)

    assert not mark_event_completed(
        call_id, EVENT, 1
    )


def test_expired_attempt_cannot_fail(call_id):

    claim_webhook_event(call_id, EVENT)

    expire_event(call_id)

    assert not mark_event_failed(
        call_id, EVENT, 1
    )


def test_stale_attempt_rejected_after_recovery(call_id):

    claim_webhook_event(call_id, EVENT)

    expire_event(call_id)

    retry = claim_webhook_event(call_id, EVENT)

    assert not mark_event_completed(
        call_id, EVENT, 1
    )

    assert mark_event_completed(
        call_id,
        EVENT,
        retry["attempt_count"]
    )


def test_completed_event_never_reclaimed(call_id):

    claim_webhook_event(call_id, EVENT)

    assert mark_event_completed(
        call_id, EVENT, 1
    )

    expire_event(call_id)

    result = claim_webhook_event(call_id, EVENT)

    assert result["accepted"] is False
    assert result["status"] == "Completed"


def test_expired_event_retry_limit(call_id):

    for attempt in range(1, MAX_ATTEMPTS + 1):

        result = claim_webhook_event(call_id, EVENT)

        assert result["accepted"] is True
        assert result["attempt_count"] == attempt

        expire_event(call_id)

    result = claim_webhook_event(call_id, EVENT)

    assert result["accepted"] is False
    assert result["status"] == "Retry limit reached"

    event = get_event(call_id, EVENT)

    assert event["processing_status"] == "Failed"
