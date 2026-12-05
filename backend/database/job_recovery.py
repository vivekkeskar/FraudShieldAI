from backend.database.connection import get_db_connection


STALE_JOB_TIMEOUT = 300
HEARTBEAT_INTERVAL = 30


def update_worker_heartbeat(call_id, worker_token):

    connection = get_db_connection()
    cursor = None

    try:
        connection.start_transaction()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id
            FROM investigation_jobs
            WHERE call_id = %s
              AND worker_token = %s
              AND status = 'Processing'
              AND updated_at >
                  TIMESTAMPADD(SECOND, -%s, NOW())
            FOR UPDATE
            """,
            (call_id, worker_token, STALE_JOB_TIMEOUT)
        )

        job = cursor.fetchone()

        if job is None:
            connection.rollback()
            return False

        cursor.execute(
            """
            UPDATE investigation_jobs
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (job[0],)
        )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def recover_stale_jobs(
    timeout_seconds=STALE_JOB_TIMEOUT,
    call_id=None
):

    if type(timeout_seconds) is not int or timeout_seconds <= 0:
        raise ValueError("Invalid recovery timeout.")

    connection = get_db_connection()
    cursor = None

    try:
        connection.start_transaction()
        cursor = connection.cursor()

        completed_query = """
            UPDATE investigation_jobs AS j
            INNER JOIN investigation_results AS r
                ON r.call_id = j.call_id
            SET j.status = 'Completed',
                j.completed_at = NOW(),
                j.worker_token = NULL,
                j.last_error = NULL
            WHERE j.status = 'Processing'
              AND j.updated_at <=
                  TIMESTAMPADD(SECOND, -%s, NOW())
        """

        params = [timeout_seconds]

        if call_id is not None:
            completed_query += " AND j.call_id = %s"
            params.append(call_id)

        cursor.execute(
            completed_query,
            tuple(params)
        )

        completed_count = cursor.rowcount

        recovery_query = """
            UPDATE investigation_jobs
            SET status = 'Failed',
                worker_token = NULL,
                last_error = 'Worker heartbeat expired.'
            WHERE status = 'Processing'
              AND updated_at <=
                  TIMESTAMPADD(SECOND, -%s, NOW())
        """

        params = [timeout_seconds]

        if call_id is not None:
            recovery_query += " AND call_id = %s"
            params.append(call_id)

        cursor.execute(
            recovery_query,
            tuple(params)
        )

        recovered_count = cursor.rowcount

        connection.commit()

        return {
            "recovered_jobs": recovered_count,
            "completed_jobs": completed_count
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def expire_test_job(call_id):

    if not call_id.startswith("RECOVERY-TEST-"):
        raise ValueError("Only recovery test jobs can be expired.")

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE investigation_jobs
            SET updated_at =
                TIMESTAMPADD(SECOND, -600, NOW())
            WHERE call_id = %s
              AND status = 'Processing'
            """,
            (call_id,)
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def test_job_recovery():

    from uuid import uuid4

    from backend.database.call_repository import (
        save_call_record
    )

    from backend.database.investigation_job_repository import (
        initialize_job_table,
        enqueue_investigation,
        claim_investigation_job,
        get_investigation_job,
        mark_job_failed
    )

    from backend.database.investigation_repository import (
        save_investigation_result
    )

    initialize_job_table()

    call_id = f"RECOVERY-TEST-{uuid4().hex[:12]}"

    save_call_record(call_id=call_id)
    enqueue_investigation(call_id)

    job = claim_investigation_job(call_id)
    assert job is not None

    token = job["worker_token"]

    print("Test job creation: PASS")

    assert update_worker_heartbeat(call_id, token)
    assert update_worker_heartbeat(call_id, token)

    print("Active worker heartbeat: PASS")

    assert not update_worker_heartbeat(
        call_id,
        "invalid-token"
    )

    print("Invalid worker token rejection: PASS")

    recovery = recover_stale_jobs(call_id=call_id)

    assert recovery["recovered_jobs"] == 0
    assert recovery["completed_jobs"] == 0

    print("Active job protection: PASS")

    expire_test_job(call_id)

    assert not update_worker_heartbeat(call_id, token)

    print("Expired worker heartbeat rejection: PASS")

    recovery = recover_stale_jobs(call_id=call_id)

    assert recovery["recovered_jobs"] == 1

    job = get_investigation_job(call_id)

    assert job["status"] == "Failed"
    assert job["worker_token"] is None

    print("Stale job recovery: PASS")

    retry = claim_investigation_job(call_id)

    assert retry is not None
    assert retry["attempt_count"] == 2
    assert retry["worker_token"] != token

    print("Recovered job retry: PASS")

    assert not update_worker_heartbeat(call_id, token)
    assert not mark_job_failed(call_id, token)

    print("Old worker token protection: PASS")

    save_investigation_result({
        "status": "completed",
        "call_id": call_id,
        "fraud_category": "UPI Fraud",
        "transaction_amount": 5000,
        "incident_description": "Synthetic UPI fraud test.",
        "risk_level": "High",
        "complaint_registered": False,
        "complaint_reference_id": None,
        "human_escalation_required": False,
        "callback_requested": False,
        "error": None,
        "is_simulated": True
    }, worker_token=retry["worker_token"])

    expire_test_job(call_id)

    recovery = recover_stale_jobs(call_id=call_id)

    assert recovery["completed_jobs"] == 1

    job = get_investigation_job(call_id)

    assert job["status"] == "Completed"
    assert job["worker_token"] is None

    print("Saved result recovery: PASS")

    assert claim_investigation_job(call_id) is None

    print("Completed job reprocessing prevention: PASS")

    print("\nJob Recovery testing completed successfully!")


if __name__ == "__main__":
    test_job_recovery()
