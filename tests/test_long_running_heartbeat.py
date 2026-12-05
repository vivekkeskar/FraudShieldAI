import time
from uuid import uuid4

from backend.database.connection import get_db_connection
from backend.database.call_repository import save_call_record

from backend.database.investigation_job_repository import (
    initialize_job_table,
    enqueue_investigation,
    claim_investigation_job,
    get_investigation_job,
    mark_job_failed
)

from backend.database.job_recovery import (
    HEARTBEAT_INTERVAL,
    recover_stale_jobs
)

from backend.services.investigation_worker import (
    WorkerHeartbeat
)


def test_long_running_heartbeat():

    initialize_job_table()

    call_id = f"LONG-HEARTBEAT-TEST-{uuid4().hex[:12]}"

    heartbeat = None

    try:

        save_call_record(call_id=call_id)
        enqueue_investigation(call_id)

        job = claim_investigation_job(call_id)

        assert job is not None

        worker_token = job["worker_token"]

        initial_job = get_investigation_job(call_id)
        initial_timestamp = initial_job["updated_at"]

        heartbeat = WorkerHeartbeat(
            call_id,
            worker_token
        )

        heartbeat.start()

        print("\nActual database heartbeat started.")
        print("Initial timestamp:", initial_timestamp)

        previous_timestamp = initial_timestamp

        for cycle in range(1, 3):

            deadline = (
                time.monotonic()
                + HEARTBEAT_INTERVAL
                + 15
            )

            while time.monotonic() < deadline:

                current_job = get_investigation_job(call_id)

                assert heartbeat.is_valid()
                assert current_job["status"] == "Processing"
                assert current_job["worker_token"] == worker_token

                if current_job["updated_at"] > previous_timestamp:

                    previous_timestamp = current_job["updated_at"]

                    print(
                        f"Heartbeat {cycle}: PASS",
                        previous_timestamp
                    )

                    break

                time.sleep(1)

            else:
                raise AssertionError(
                    "Database heartbeat was not updated."
                )

        recovery = recover_stale_jobs(call_id=call_id)

        assert recovery["recovered_jobs"] == 0
        assert recovery["completed_jobs"] == 0

        print("Active worker recovery protection: PASS")

        heartbeat.stop()

        assert not heartbeat.thread.is_alive()

        print("Heartbeat thread shutdown: PASS")

        assert mark_job_failed(call_id, worker_token)

        print("Worker ownership validation: PASS")

    finally:

        if heartbeat is not None:
            heartbeat.stop()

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
                    (call_id,)
                )

            connection.commit()

        finally:
            cursor.close()
            connection.close()
