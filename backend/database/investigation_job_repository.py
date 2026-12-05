from uuid import uuid4

from backend.database.connection import get_db_connection
from backend.database.call_repository import save_call_record


MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 30
WORKER_LEASE_SECONDS = 300


def initialize_job_table():

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS investigation_jobs (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                call_id VARCHAR(100) NOT NULL UNIQUE,

                status ENUM(
                    'Pending',
                    'Processing',
                    'Completed',
                    'Failed'
                ) NOT NULL DEFAULT 'Pending',

                attempt_count INT NOT NULL DEFAULT 0,
                worker_token VARCHAR(64),
                last_error VARCHAR(255),

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP NULL DEFAULT NULL,
                completed_at TIMESTAMP NULL DEFAULT NULL,

                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP,

                INDEX idx_job_status (status),

                FOREIGN KEY (call_id)
                    REFERENCES call_records(call_id)
                    ON DELETE RESTRICT
            ) ENGINE=InnoDB
        """)

        connection.commit()

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def validate_call_id(call_id):

    if (
        not isinstance(call_id, str)
        or not call_id.strip()
        or len(call_id) > 100
    ):
        raise ValueError("Invalid call ID.")


def enqueue_investigation(call_id):

    validate_call_id(call_id)

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO investigation_jobs (
                call_id,
                status
            )
            VALUES (%s, 'Pending')
            ON DUPLICATE KEY UPDATE id = id
        """, (call_id,))

        connection.commit()

        return {
            "queued": True,
            "call_id": call_id
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def get_investigation_job(call_id):

    validate_call_id(call_id)

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM investigation_jobs
            WHERE call_id = %s
        """, (call_id,))

        return cursor.fetchone()

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def claim_investigation_job(
    call_id=None,
    *,
    retry_delay_seconds=0
):

    if (
        type(retry_delay_seconds) is not int
        or retry_delay_seconds < 0
    ):
        raise ValueError("Invalid retry delay.")

    if call_id is not None:
        validate_call_id(call_id)

    connection = get_db_connection()
    cursor = None

    try:

        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT *
            FROM investigation_jobs
            WHERE attempt_count < %s
              AND (
                  status = 'Pending'
                  OR (
                      status = 'Failed'
                      AND updated_at <=
                          TIMESTAMPADD(SECOND, -%s, NOW())
                  )
              )
        """

        params = [MAX_ATTEMPTS, retry_delay_seconds]

        if call_id is not None:

            query += " AND call_id = %s"
            params.append(call_id)

        query += """
            ORDER BY id ASC
            LIMIT 1
            FOR UPDATE SKIP LOCKED
        """

        cursor.execute(query, tuple(params))

        job = cursor.fetchone()

        if job is None:

            connection.commit()
            return None

        worker_token = uuid4().hex

        cursor.execute("""
            UPDATE investigation_jobs
            SET status = 'Processing',
                attempt_count = attempt_count + 1,
                worker_token = %s,
                started_at = NOW(),
                completed_at = NULL,
                last_error = NULL
            WHERE id = %s
        """, (
            worker_token,
            job["id"]
        ))

        connection.commit()

        return {
            "job_id": job["id"],
            "call_id": job["call_id"],
            "status": "Processing",
            "worker_token": worker_token,
            "attempt_count": job["attempt_count"] + 1
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        if cursor is not None:
            cursor.close()

        connection.close()


def update_job_status(
    call_id,
    worker_token,
    status
):

    validate_call_id(call_id)

    if status not in ("Completed", "Failed"):
        raise ValueError("Invalid job status.")

    if not isinstance(worker_token, str) or not worker_token:
        raise ValueError("Invalid worker token.")

    connection = get_db_connection()
    cursor = None

    try:

        cursor = connection.cursor()

        if status == "Completed":

            cursor.execute("""
                UPDATE investigation_jobs AS j
                SET status = 'Completed',
                    completed_at = NOW(),
                    last_error = NULL,
                    worker_token = NULL
                WHERE j.call_id = %s
                  AND j.worker_token = %s
                  AND j.status = 'Processing'
                  AND j.updated_at >
                      TIMESTAMPADD(SECOND, -%s, NOW())
                  AND EXISTS (
                      SELECT 1
                      FROM investigation_results AS r
                      WHERE r.call_id = j.call_id
                  )
            """, (
                call_id,
                worker_token,
                WORKER_LEASE_SECONDS
            ))

        else:

            cursor.execute("""
                UPDATE investigation_jobs
                SET status = 'Failed',
                    last_error = 'Investigation processing failed.',
                    worker_token = NULL
                WHERE call_id = %s
                  AND worker_token = %s
                  AND status = 'Processing'
                  AND updated_at >
                      TIMESTAMPADD(SECOND, -%s, NOW())
            """, (
                call_id,
                worker_token,
                WORKER_LEASE_SECONDS
            ))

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


def mark_job_completed(call_id, worker_token):

    return update_job_status(
        call_id,
        worker_token,
        "Completed"
    )


def mark_job_failed(call_id, worker_token):

    return update_job_status(
        call_id,
        worker_token,
        "Failed"
    )


def test_investigation_job_repository():

    from backend.database.investigation_repository import (
        save_investigation_result
    )

    print(
        "Testing FraudShield Investigation Job Repository...\n"
    )

    initialize_job_table()

    print("Investigation job table creation: PASS")

    call_id = f"JOB-TEST-{uuid4().hex[:12]}"

    save_call_record(call_id=call_id)

    enqueue_investigation(call_id)

    job = get_investigation_job(call_id)

    assert job["status"] == "Pending"

    print("Investigation job creation: PASS")

    original_id = job["id"]

    enqueue_investigation(call_id)

    job = get_investigation_job(call_id)

    assert job["id"] == original_id

    print("Duplicate job creation protection: PASS")

    claimed = claim_investigation_job(call_id)

    assert claimed is not None
    assert claimed["status"] == "Processing"
    assert claimed["attempt_count"] == 1

    print("Job claiming: PASS")

    duplicate_claim = claim_investigation_job(call_id)

    assert duplicate_claim is None

    print("Repeated job claiming protection: PASS")

    updated = mark_job_completed(
        call_id,
        claimed["worker_token"]
    )

    assert updated is False

    print("Completion without saved result prevention: PASS")

    updated = mark_job_failed(
        call_id,
        claimed["worker_token"]
    )

    assert updated is True

    job = get_investigation_job(call_id)

    assert job["status"] == "Failed"

    print("Failed job status handling: PASS")

    retry = claim_investigation_job(call_id)

    assert retry is not None
    assert retry["attempt_count"] == 2

    print("Failed job retry: PASS")

    stale_update = mark_job_failed(
        call_id,
        claimed["worker_token"]
    )

    assert stale_update is False

    print("Stale worker token rejection: PASS")

    save_investigation_result({
        "status": "completed",
        "call_id": call_id,
        "fraud_category": "UPI Fraud",
        "transaction_amount": 5000.0,
        "incident_description": (
            "Synthetic unauthorized UPI transaction."
        ),
        "risk_level": "High",
        "risk_reason": "Reported financial loss.",
        "safety_guidance": "Contact the bank immediately.",
        "human_escalation_required": True,
        "escalation_reason": "Human review required.",
        "callback_requested": False,
        "final_response": "Simulated investigation completed.",
        "complaint_registered": False,
        "complaint_reference_id": None,
        "error": None,
        "is_simulated": True
    }, worker_token=retry["worker_token"])

    completed = mark_job_completed(
        call_id,
        retry["worker_token"]
    )

    assert completed is True

    job = get_investigation_job(call_id)

    assert job["status"] == "Completed"

    print("Successful job completion: PASS")

    assert claim_investigation_job(call_id) is None

    print("Completed job reprocessing prevention: PASS")

    failed_call_id = (
        f"JOB-FAILED-TEST-{uuid4().hex[:12]}"
    )

    save_call_record(call_id=failed_call_id)

    enqueue_investigation(failed_call_id)

    for attempt in range(MAX_ATTEMPTS):

        claimed_job = claim_investigation_job(
            failed_call_id
        )

        assert claimed_job is not None

        assert claimed_job["attempt_count"] == attempt + 1

        assert mark_job_failed(
            failed_call_id,
            claimed_job["worker_token"]
        )

    assert claim_investigation_job(
        failed_call_id
    ) is None

    print("Maximum retry limit enforcement: PASS")

    print(f"\nCompleted Test Call ID: {call_id}")
    print(f"Failed Test Call ID: {failed_call_id}")

    print(
        "\nInvestigation Job Repository "
        "testing completed successfully!"
    )


if __name__ == "__main__":

    test_investigation_job_repository()