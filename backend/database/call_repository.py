from uuid import uuid4

from backend.database.connection import get_db_connection
from backend.api.privacy import sanitize_transcript


def sanitize_optional_text(value):

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Invalid text value.")

    return sanitize_transcript(value)[
        "sanitized_transcript"
    ]


def save_call_record(
    call_id,
    transcript=None,
    call_summary=None,
    preferred_language=None,
    user_sentiment=None,
    call_successful=None,
    duration_seconds=None,
    *,
    transaction_connection=None
):

    if (
        not isinstance(call_id, str)
        or not call_id.strip()
        or len(call_id) > 100
    ):
        raise ValueError("Invalid call ID.")

    if preferred_language not in (
        None, "English", "Hindi", "Other", "Unknown"
    ):
        raise ValueError("Invalid preferred language.")

    if user_sentiment not in (
        None, "Positive", "Negative",
        "Neutral", "Unknown"
    ):
        raise ValueError("Invalid user sentiment.")

    if (
        call_successful is not None
        and not isinstance(call_successful, bool)
    ):
        raise ValueError("Invalid call success value.")

    if duration_seconds is not None:

        if (
            type(duration_seconds) is not int
            or duration_seconds < 0
        ):
            raise ValueError("Invalid call duration.")

    sanitized_transcript = sanitize_optional_text(
        transcript
    )

    sanitized_summary = sanitize_optional_text(
        call_summary
    )

    owns_connection = transaction_connection is None

    connection = (
        get_db_connection()
        if owns_connection
        else transaction_connection
    )

    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO call_records (
                call_id,
                sanitized_transcript,
                call_summary,
                preferred_language,
                user_sentiment,
                call_successful,
                duration_seconds
            )
            VALUES (
                %s, %s, %s,
                COALESCE(%s, 'Unknown'),
                %s, %s, %s
            )
            ON DUPLICATE KEY UPDATE

                sanitized_transcript = COALESCE(
                    NULLIF(%s, ''),
                    sanitized_transcript
                ),

                call_summary = COALESCE(
                    NULLIF(%s, ''),
                    call_summary
                ),

                preferred_language = COALESCE(
                    NULLIF(%s, 'Unknown'),
                    preferred_language
                ),

                user_sentiment = COALESCE(
                    NULLIF(%s, 'Unknown'),
                    user_sentiment
                ),

                call_successful = COALESCE(
                    %s,
                    call_successful
                ),

                duration_seconds = COALESCE(
                    %s,
                    duration_seconds
                )
            """,
            (
                call_id,
                sanitized_transcript,
                sanitized_summary,
                preferred_language,
                user_sentiment,
                call_successful,
                duration_seconds,

                sanitized_transcript,
                sanitized_summary,
                preferred_language,
                user_sentiment,
                call_successful,
                duration_seconds
            )
        )

        if owns_connection:
            connection.commit()

        return {
            "saved": True,
            "call_id": call_id
        }

    except Exception:

        if owns_connection:
            connection.rollback()

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if owns_connection:
            connection.close()


def get_call_record(call_id):

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *
            FROM call_records
            WHERE call_id = %s
            """,
            (call_id,)
        )

        return cursor.fetchone()

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def test_call_repository():

    print(
        "Testing FraudShield Call Repository...\n"
    )

    call_id = f"CALL-TEST-{uuid4().hex[:12]}"

    result = save_call_record(
        call_id=call_id
    )

    assert result["saved"] is True

    print("New call record creation: PASS")

    record = get_call_record(call_id)

    assert record is not None
    assert record["call_id"] == call_id

    print("Call record retrieval: PASS")

    save_call_record(
        call_id=call_id,
        transcript=(
            "Customer reported UPI fraud "
            "of 5000 rupees. "
            "My OTP is 123456."
        ),
        duration_seconds=120
    )

    record = get_call_record(call_id)

    assert "123456" not in (
        record["sanitized_transcript"]
    )

    assert "[REDACTED_OTP]" in (
        record["sanitized_transcript"]
    )

    print("Transcript privacy protection: PASS")

    assert "5000 rupees" in (
        record["sanitized_transcript"]
    )

    print("Transaction amount preservation: PASS")

    save_call_record(
        call_id=call_id,
        call_summary=(
            "Customer reported unauthorized "
            "UPI transaction of 5000 rupees."
        ),
        preferred_language="English",
        user_sentiment="Neutral",
        call_successful=True
    )

    record = get_call_record(call_id)

    assert record["preferred_language"] == "English"
    assert record["user_sentiment"] == "Neutral"
    assert bool(record["call_successful"]) is True

    print("Call analysis information storage: PASS")

    assert record["duration_seconds"] == 120

    assert "5000 rupees" in (
        record["sanitized_transcript"]
    )

    print("Existing call information preservation: PASS")

    original_id = record["id"]

    save_call_record(
        call_id=call_id
    )

    record = get_call_record(call_id)

    assert record["id"] == original_id

    print("Duplicate call record prevention: PASS")

    assert record["preferred_language"] == "English"
    assert record["duration_seconds"] == 120

    print("Empty update protection: PASS")

    try:

        save_call_record(
            call_id=call_id,
            duration_seconds=-10
        )

    except ValueError:

        print("Invalid duration rejection: PASS")

    else:

        raise AssertionError(
            "Invalid duration was accepted."
        )

    print(f"\nTest Call ID: {call_id}")

    print(
        "\nCall Repository testing "
        "completed successfully!"
    )


if __name__ == "__main__":

    test_call_repository()