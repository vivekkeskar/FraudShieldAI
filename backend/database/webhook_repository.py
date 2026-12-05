from uuid import uuid4

from backend.database.connection import get_db_connection


SUPPORTED_EVENTS = {
    "call_started",
    "call_ended",
    "call_analyzed"
}

MAX_ATTEMPTS = 3
WEBHOOK_LEASE_SECONDS = 300


def validate_event(call_id, event_type):

    if (
        not isinstance(call_id, str)
        or not call_id.strip()
        or len(call_id) > 100
    ):
        raise ValueError("Invalid call ID.")

    if event_type not in SUPPORTED_EVENTS:
        raise ValueError("Unsupported webhook event.")


def claim_webhook_event(call_id, event_type):

    validate_event(call_id, event_type)

    connection = get_db_connection()
    cursor = None

    try:

        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            INSERT INTO webhook_events (
                call_id,
                event_type,
                processing_status,
                attempt_count
            )
            VALUES (%s, %s, 'Pending', 0)
            ON DUPLICATE KEY UPDATE
                id = id
            """,
            (call_id, event_type)
        )

        cursor.execute(
            """
            SELECT
                id,
                processing_status,
                attempt_count,
                (
                    updated_at <= TIMESTAMPADD(
                        SECOND, -%s, NOW()
                    )
                ) AS lease_expired
            FROM webhook_events
            WHERE call_id = %s
              AND event_type = %s
            FOR UPDATE
            """,
            (
                WEBHOOK_LEASE_SECONDS,
                call_id,
                event_type
            )
        )

        event = cursor.fetchone()

        status = event["processing_status"]
        attempts = event["attempt_count"]

        if status == "Completed" or (
            status == "Processing"
            and not event["lease_expired"]
        ):

            connection.commit()

            return {
                "accepted": False,
                "duplicate": True,
                "status": status
            }

        if attempts >= MAX_ATTEMPTS:

            if status == "Processing":

                cursor.execute(
                    '''
                    UPDATE webhook_events
                    SET processing_status = 'Failed',
                        processed_at = NULL
                    WHERE id = %s
                    ''',
                    (event["id"],)
                )

            connection.commit()

            return {
                "accepted": False,
                "duplicate": True,
                "status": "Retry limit reached"
            }

        cursor.execute(
            """
            UPDATE webhook_events
            SET processing_status = 'Processing',
                attempt_count = attempt_count + 1,
                processed_at = NULL,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (event["id"],)
        )

        connection.commit()

        return {
            "accepted": True,
            "duplicate": False,
            "status": "Processing",
            "attempt_count": attempts + 1
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def update_event_status(
    call_id,
    event_type,
    status,
    attempt_count
):

    validate_event(call_id, event_type)

    if status not in ("Completed", "Failed"):
        raise ValueError("Invalid processing status.")

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE webhook_events
            SET processing_status = %s,
                processed_at = CASE
                    WHEN %s = 'Completed'
                    THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            WHERE call_id = %s
              AND event_type = %s
              AND processing_status = 'Processing'
              AND attempt_count = %s
              AND updated_at >
                  TIMESTAMPADD(SECOND, -%s, NOW())
            """,
            (
                status,
                status,
                call_id,
                event_type,
                attempt_count,
                WEBHOOK_LEASE_SECONDS
            )
        )

        updated = cursor.rowcount == 1

        connection.commit()

        return updated

    except Exception:

        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def mark_event_completed(
    call_id,
    event_type,
    attempt_count
):

    return update_event_status(
        call_id,
        event_type,
        "Completed",
        attempt_count
    )


def mark_event_failed(
    call_id,
    event_type,
    attempt_count
):

    return update_event_status(
        call_id,
        event_type,
        "Failed",
        attempt_count
    )


def get_event(call_id, event_type):

    validate_event(call_id, event_type)

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM webhook_events
            WHERE call_id = %s
              AND event_type = %s
            """,
            (call_id, event_type)
        )

        return cursor.fetchone()

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def test_webhook_repository():

    print(
        "Testing FraudShield Webhook Repository...\n"
    )

    call_id = (
        f"DEDUP-TEST-{uuid4().hex[:12]}"
    )

    event_type = "call_ended"

    result = claim_webhook_event(
        call_id,
        event_type
    )

    assert result["accepted"] is True
    assert result["attempt_count"] == 1

    print("New webhook event acceptance: PASS")

    duplicate = claim_webhook_event(
        call_id,
        event_type
    )

    assert duplicate["accepted"] is False
    assert duplicate["duplicate"] is True

    print("Processing event duplicate rejection: PASS")

    assert mark_event_completed(
        call_id,
        event_type,
        1
    )

    event = get_event(call_id, event_type)

    assert event["processing_status"] == "Completed"
    assert event["processed_at"] is not None

    print("Event completion update: PASS")

    duplicate = claim_webhook_event(
        call_id,
        event_type
    )

    assert duplicate["accepted"] is False
    assert duplicate["status"] == "Completed"

    print("Completed event duplicate rejection: PASS")

    result = claim_webhook_event(
        call_id,
        "call_analyzed"
    )

    assert result["accepted"] is True

    print("Different event type acceptance: PASS")

    assert mark_event_failed(
        call_id,
        "call_analyzed",
        1
    )

    event = get_event(
        call_id,
        "call_analyzed"
    )

    assert event["processing_status"] == "Failed"

    print("Failed event status update: PASS")

    result = claim_webhook_event(
        call_id,
        "call_analyzed"
    )

    assert result["accepted"] is True
    assert result["attempt_count"] == 2

    print("Failed event retry: PASS")

    assert not mark_event_completed(
        call_id,
        "call_analyzed",
        1
    )

    print("Stale attempt update rejection: PASS")

    assert mark_event_failed(
        call_id,
        "call_analyzed",
        2
    )

    result = claim_webhook_event(
        call_id,
        "call_analyzed"
    )

    assert result["attempt_count"] == 3

    assert mark_event_failed(
        call_id,
        "call_analyzed",
        3
    )

    result = claim_webhook_event(
        call_id,
        "call_analyzed"
    )

    assert result["accepted"] is False
    assert result["status"] == "Retry limit reached"

    print("Maximum retry limit enforcement: PASS")

    print(f"\nTest Call ID: {call_id}")

    print(
        "\nWebhook Repository testing "
        "completed successfully!"
    )


if __name__ == "__main__":

    test_webhook_repository()