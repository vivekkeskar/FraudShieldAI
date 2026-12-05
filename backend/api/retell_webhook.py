import json
import logging

from uuid import uuid4

from fastapi import APIRouter, Request, HTTPException
from starlette.concurrency import run_in_threadpool

from backend.api.webhook_security import (
    verify_retell_signature
)

from backend.api.privacy import sanitize_transcript
from backend.database.connection import get_db_connection

from backend.database.webhook_repository import (
    WEBHOOK_LEASE_SECONDS,
    claim_webhook_event,
    mark_event_completed,
    mark_event_failed
)

from backend.database.call_repository import (
    save_call_record,
    get_call_record
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/webhooks",
    tags=["Retell Webhooks"]
)

SUPPORTED_EVENTS = {
    "call_started",
    "call_ended",
    "call_analyzed"
}

MAX_PAYLOAD_SIZE = 2 * 1024 * 1024


def process_webhook_event(payload: dict) -> dict:

    if not isinstance(payload, dict):
        raise ValueError("Invalid webhook payload.")

    event = payload.get("event")

    if not isinstance(event, str) or not event.strip():
        raise ValueError("Webhook event is required.")

    if event not in SUPPORTED_EVENTS:

        return {
            "status": "ignored",
            "event": event
        }

    call = payload.get("call")

    if not isinstance(call, dict):
        raise ValueError("Call information is required.")

    call_id = call.get("call_id")

    if (
        not isinstance(call_id, str)
        or not call_id.strip()
        or len(call_id) > 100
    ):
        raise ValueError("Invalid call ID.")

    transcript = call.get("transcript")

    if transcript is None:
        transcript = ""

    if not isinstance(transcript, str):
        raise ValueError("Invalid transcript.")

    privacy_result = sanitize_transcript(transcript)

    return {
        "status": "validated",
        "event": event,
        "call_id": call_id,
        "sanitized_transcript": (
            privacy_result["sanitized_transcript"]
        ),
        "sensitive_information_detected": (
            privacy_result[
                "sensitive_information_detected"
            ]
        ),
        "detected_categories": (
            privacy_result["detected_categories"]
        ),
        "is_simulated": True
    }


def extract_duration(call):

    duration_ms = call.get("duration_ms")

    if (
        type(duration_ms) is int
        and duration_ms >= 0
    ):
        return duration_ms // 1000

    start = call.get("start_timestamp")
    end = call.get("end_timestamp")

    if (
        type(start) is int
        and type(end) is int
        and end >= start
    ):
        return (end - start) // 1000

    return None


def normalize_choice(value, allowed):

    if not isinstance(value, str):
        return None

    value = value.strip().title()

    if value in allowed:
        return value

    return None


def store_call_information(
    payload,
    result,
    *,
    transaction_connection=None
):

    event = result["event"]
    call_id = result["call_id"]

    call = payload["call"]

    if event == "call_started":

        save_call_record(
            transaction_connection=transaction_connection,
            call_id=call_id
        )

    elif event == "call_ended":

        save_call_record(
            transaction_connection=transaction_connection,
            call_id=call_id,
            transcript=result["sanitized_transcript"],
            duration_seconds=extract_duration(call)
        )

    elif event == "call_analyzed":

        analysis = call.get("call_analysis") or {}

        if not isinstance(analysis, dict):
            raise ValueError("Invalid call analysis.")

        custom_data = (
            analysis.get("custom_analysis_data") or {}
        )

        if not isinstance(custom_data, dict):
            raise ValueError("Invalid custom analysis.")

        preferred_language = normalize_choice(
            custom_data.get("preferred_language"),
            {"English", "Hindi", "Other", "Unknown"}
        )

        user_sentiment = normalize_choice(
            analysis.get("user_sentiment"),
            {"Positive", "Negative", "Neutral", "Unknown"}
        )

        call_successful = analysis.get(
            "call_successful"
        )

        if type(call_successful) is not bool:
            call_successful = None

        call_summary = analysis.get("call_summary")

        if not isinstance(call_summary, str):
            call_summary = None

        save_call_record(
            transaction_connection=transaction_connection,
            call_id=call_id,
            transcript=result["sanitized_transcript"],
            call_summary=call_summary,
            preferred_language=preferred_language,
            user_sentiment=user_sentiment,
            call_successful=call_successful,
            duration_seconds=extract_duration(call)
        )

    return True


def process_event_with_deduplication(payload: dict):

    result = process_webhook_event(payload)

    if result["status"] == "ignored":
        return result

    call_id = result["call_id"]
    event_type = result["event"]

    claim = claim_webhook_event(
        call_id,
        event_type
    )

    if not claim["accepted"]:

        if claim["status"] == "Processing":

            raise HTTPException(
                status_code=503,
                detail="Event processing is in progress."
            )

        if claim["status"] == "Retry limit reached":

            raise HTTPException(
                status_code=503,
                detail="Event retry limit reached."
            )

        return {
            "status": "duplicate",
            "event": event_type,
            "call_id": call_id,
            "processing_status": claim["status"],
            "is_simulated": True
        }

    attempt_count = claim["attempt_count"]

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id
            FROM webhook_events
            WHERE call_id = %s
              AND event_type = %s
              AND processing_status = 'Processing'
              AND attempt_count = %s
              AND updated_at >
                  TIMESTAMPADD(SECOND, -%s, NOW())
            FOR UPDATE
            """,
            (
                call_id,
                event_type,
                attempt_count,
                WEBHOOK_LEASE_SECONDS
            )
        )

        if cursor.fetchone() is None:
            raise RuntimeError("Webhook ownership lost.")

        # Serialize webhook updates for the same call.
        save_call_record(
            call_id=call_id,
            transaction_connection=connection
        )

        cursor.execute(
            """
            SELECT sanitized_transcript
            FROM call_records
            WHERE call_id = %s
            FOR UPDATE
            """,
            (call_id,)
        )

        existing_record = cursor.fetchone()

        cursor.execute(
            """
            SELECT id
            FROM investigation_jobs
            WHERE call_id = %s
            FOR UPDATE
            """,
            (call_id,)
        )

        existing_job = cursor.fetchone()

        storage_result = dict(result)

        transcript_preserved = False

        if (
            existing_job is not None
            and existing_record
            and (
                existing_record["sanitized_transcript"] or ""
            ).strip()
        ):

            storage_result["sanitized_transcript"] = (
                existing_record["sanitized_transcript"]
            )

            transcript_preserved = True

        store_call_information(
            payload,
            storage_result,
            transaction_connection=connection
        )

        result["transcript_preserved"] = transcript_preserved

        cursor.execute(
            """
            SELECT sanitized_transcript
            FROM call_records
            WHERE call_id = %s
            FOR UPDATE
            """,
            (call_id,)
        )

        record = cursor.fetchone()

        job_queued = False

        if (
            event_type in ("call_ended", "call_analyzed")
            and record
            and (record["sanitized_transcript"] or "").strip()
        ):

            cursor.execute(
                """
                INSERT INTO investigation_jobs (
                    call_id,
                    status
                )
                VALUES (%s, 'Pending')
                ON DUPLICATE KEY UPDATE id = id
                """,
                (call_id,)
            )

            job_queued = True

        cursor.execute(
            """
            UPDATE webhook_events
            SET processing_status = 'Completed',
                processed_at = CURRENT_TIMESTAMP
            WHERE call_id = %s
              AND event_type = %s
              AND processing_status = 'Processing'
              AND attempt_count = %s
            """,
            (call_id, event_type, attempt_count)
        )

        if cursor.rowcount != 1:
            raise RuntimeError(
                "Unable to complete webhook event."
            )

        connection.commit()

        result["processing_status"] = "Completed"
        result["attempt_count"] = attempt_count
        result["call_record_saved"] = True
        result["investigation_queued"] = job_queued

        return result

    except Exception:

        if connection is not None:
            connection.rollback()

        try:

            mark_event_failed(
                call_id,
                event_type,
                attempt_count
            )

        except Exception:

            logger.error(
                "Unable to update failed event status."
            )

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


@router.post("/retell")
async def retell_webhook(request: Request):

    signature = request.headers.get(
        "X-Retell-Signature"
    )

    raw_body = bytearray()

    async for chunk in request.stream():

        if len(raw_body) + len(chunk) > MAX_PAYLOAD_SIZE:

            raise HTTPException(
                status_code=413,
                detail="Webhook payload too large."
            )

        raw_body.extend(chunk)

    raw_body = bytes(raw_body)

    verify_retell_signature(
        raw_body,
        signature
    )

    try:

        payload = json.loads(raw_body)

    except (json.JSONDecodeError, UnicodeDecodeError):

        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload."
        )

    try:

        result = await run_in_threadpool(
            process_event_with_deduplication,
            payload
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid webhook event data."
        )

    except HTTPException:

        raise

    except Exception:

        logger.error("Webhook processing failed.")

        raise HTTPException(
            status_code=503,
            detail="Webhook processing unavailable."
        )

    return {
        "status": result["status"],
        "event": result["event"],
        "processing_status": result.get(
            "processing_status"
        ),
        "call_record_saved": result.get(
            "call_record_saved",
            False
        ),
        "is_simulated": True
    }


def test_retell_webhook():

    print(
        "Testing FraudShield Webhook Storage...\n"
    )

    call_id = f"STORAGE-TEST-{uuid4().hex[:12]}"

    started_payload = {
        "event": "call_started",
        "call": {
            "call_id": call_id
        }
    }

    result = process_event_with_deduplication(
        started_payload
    )

    assert result["call_record_saved"] is True

    record = get_call_record(call_id)

    assert record is not None

    print("Automatic call record creation: PASS")

    duplicate = process_event_with_deduplication(
        started_payload
    )

    assert duplicate["status"] == "duplicate"

    print("Duplicate call started protection: PASS")

    ended_payload = {
        "event": "call_ended",
        "call": {
            "call_id": call_id,
            "duration_ms": 120000,
            "transcript": (
                "Customer reported UPI fraud "
                "of 5000 rupees. "
                "My OTP is 123456."
            )
        }
    }

    result = process_event_with_deduplication(
        ended_payload
    )

    assert result["processing_status"] == "Completed"

    record = get_call_record(call_id)

    assert "[REDACTED_OTP]" in (
        record["sanitized_transcript"]
    )

    assert "123456" not in (
        record["sanitized_transcript"]
    )

    print("Automatic sanitized transcript storage: PASS")

    assert "5000 rupees" in (
        record["sanitized_transcript"]
    )

    print("Transaction amount preservation: PASS")

    assert record["duration_seconds"] == 120

    print("Call duration storage: PASS")

    duplicate = process_event_with_deduplication(
        ended_payload
    )

    assert duplicate["status"] == "duplicate"

    print("Duplicate call ended protection: PASS")

    analyzed_payload = {
        "event": "call_analyzed",
        "call": {
            "call_id": call_id,
            "call_analysis": {
                "call_summary": (
                    "Customer reported unauthorized "
                    "UPI transaction of 5000 rupees."
                ),
                "user_sentiment": "Neutral",
                "call_successful": True,
                "custom_analysis_data": {
                    "preferred_language": "English"
                }
            }
        }
    }

    result = process_event_with_deduplication(
        analyzed_payload
    )

    assert result["call_record_saved"] is True

    record = get_call_record(call_id)

    assert record["preferred_language"] == "English"
    assert record["user_sentiment"] == "Neutral"
    assert bool(record["call_successful"]) is True

    print("Automatic call analysis storage: PASS")

    assert record["duration_seconds"] == 120

    assert "[REDACTED_OTP]" in (
        record["sanitized_transcript"]
    )

    print("Existing information preservation: PASS")

    duplicate = process_event_with_deduplication(
        analyzed_payload
    )

    assert duplicate["status"] == "duplicate"

    print("Duplicate call analyzed protection: PASS")

    result = process_event_with_deduplication({
        "event": "unknown_event"
    })

    assert result["status"] == "ignored"

    print("Unsupported event handling: PASS")

    try:

        process_event_with_deduplication({
            "event": "call_ended",
            "call": {}
        })

    except ValueError:

        print("Missing call ID rejection: PASS")

    else:

        raise AssertionError(
            "Invalid call ID was accepted."
        )

    print(f"\nTest Call ID: {call_id}")

    print(
        "\nWebhook Storage Integration "
        "completed successfully!"
    )


if __name__ == "__main__":

    test_retell_webhook()