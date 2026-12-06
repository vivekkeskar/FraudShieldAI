import logging
import time
import argparse
import signal
import json

from uuid import uuid4
from threading import Event, Thread
from unittest.mock import patch

from backend.database.job_recovery import (
    update_worker_heartbeat,
    recover_stale_jobs,
    HEARTBEAT_INTERVAL
)

from backend.database.call_repository import (
    save_call_record
)

from backend.database.investigation_repository import (
    get_investigation_result
)

from backend.database.investigation_job_repository import (
    RETRY_DELAY_SECONDS,
    initialize_job_table,
    enqueue_investigation,
    claim_investigation_job,
    get_investigation_job,
    mark_job_completed,
    mark_job_failed
)

from backend.services.investigation_service import (
    run_call_investigation
)


logger = logging.getLogger(__name__)

POLL_INTERVAL = 5



class WorkerHeartbeat:

    def __init__(
        self,
        call_id,
        worker_token,
        interval=HEARTBEAT_INTERVAL
    ):
        self.call_id = call_id
        self.worker_token = worker_token
        self.interval = interval

        self.stop_event = Event()
        self.ownership_lost = Event()

        self.thread = Thread(
            target=self.run,
            daemon=True
        )

    def start(self):
        self.thread.start()

    def run(self):

        while not self.stop_event.wait(self.interval):

            try:

                updated = update_worker_heartbeat(
                    self.call_id,
                    self.worker_token
                )

                if not updated:
                    self.ownership_lost.set()
                    logger.warning("Worker ownership lost.")
                    return

                logger.info("Worker heartbeat updated.")

            except Exception:
                self.ownership_lost.set()
                logger.error("Worker heartbeat failed.")
                return

    def stop(self):

        self.stop_event.set()

        if self.thread.is_alive():
            self.thread.join()

    def is_valid(self):

        return not self.ownership_lost.is_set()


def process_next_job(call_id=None):

    job = claim_investigation_job(
        call_id,
        retry_delay_seconds=RETRY_DELAY_SECONDS
    )

    if job is None:
        return None

    call_id = job["call_id"]
    worker_token = job["worker_token"]
    attempt_count = job["attempt_count"]

    heartbeat = WorkerHeartbeat(
        call_id,
        worker_token
    )

    logger.info(
        "Processing investigation job. Attempt: %s",
        attempt_count
    )

    try:

        heartbeat.start()

        result = run_call_investigation(
            call_id,
            worker_token=worker_token
        )

        heartbeat.stop()

        if not heartbeat.is_valid():
            raise RuntimeError("Worker ownership lost.")

        if result.get("status") != "completed":

            raise RuntimeError(
                "Investigation did not complete."
            )

        if result.get("result_saved") is not True:

            raise RuntimeError(
                "Investigation result was not saved."
            )

        completed = mark_job_completed(
            call_id,
            worker_token
        )

        if not completed:

            raise RuntimeError(
                "Unable to complete investigation job."
            )

        logger.info(
            "Investigation job completed successfully."
        )

        return {
            "call_id": call_id,
            "status": "Completed",
            "attempt_count": attempt_count,
            "fraud_category": result.get(
                "fraud_category"
            ),
            "risk_level": result.get(
                "risk_level"
            ),
            "transaction_amount": result.get(
                "transaction_amount"
            ),
            "cached": result.get("cached", False),
            "result_saved": True,
            "is_simulated": True
        }

    except Exception:

        logger.error(
            "Investigation job processing failed."
        )

        heartbeat.stop()

        try:

            updated = False

            if heartbeat.is_valid():
                updated = mark_job_failed(
                    call_id,
                    worker_token
                )

        except Exception:

            updated = False

            logger.error(
                "Unable to update failed job status."
            )

        return {
            "call_id": call_id,
            "status": (
                "Failed" if updated else "Uncertain"
            ),
            "attempt_count": attempt_count,
            "error": "Investigation processing failed.",
            "is_simulated": True
        }


    finally:

        heartbeat.stop()


def run_worker(shutdown_event=None):

    initialize_job_table()

    standalone = shutdown_event is None

    if standalone:
        shutdown_event = Event()

    def request_shutdown(signum, frame):
        shutdown_event.set()

    if standalone:
        previous_sigint = signal.signal(
            signal.SIGINT,
            request_shutdown
        )

        previous_sigterm = signal.signal(
            signal.SIGTERM,
            request_shutdown
        )

    print("FraudShield Investigation Worker started.")
    print("Waiting for investigation jobs...")
    print("Press Ctrl+C to stop.\\n")

    try:

        while not shutdown_event.is_set():

            try:

                recovery = recover_stale_jobs()

                if (
                    recovery["recovered_jobs"] > 0
                    or recovery["completed_jobs"] > 0
                ):
                    logger.info(
                        "Job recovery completed: %s",
                        recovery
                    )

                if shutdown_event.is_set():
                    break

                result = process_next_job()

                if result is not None:

                    print(
                        json.dumps(
                            result,
                            indent=4
                        )
                    )

            except Exception:

                logger.error(
                    "Worker operation failed."
                )

            shutdown_event.wait(POLL_INTERVAL)

    finally:

        if standalone:
            signal.signal(
                signal.SIGINT,
                previous_sigint
            )

            signal.signal(
                signal.SIGTERM,
                previous_sigterm
            )

        print(
            "\\nFraudShield Investigation Worker stopped safely."
        )


def test_heartbeat():

    print("\nTesting Worker Heartbeat...\n")

    with patch(
        __name__ + ".update_worker_heartbeat",
        return_value=True
    ) as mock_update:

        heartbeat = WorkerHeartbeat(
            "HEARTBEAT-TEST",
            "test-token",
            interval=0.05
        )

        heartbeat.start()

        try:

            deadline = time.monotonic() + 3

            while (
                mock_update.call_count < 2
                and time.monotonic() < deadline
            ):
                time.sleep(0.01)

            assert mock_update.call_count >= 2
            assert heartbeat.is_valid()

            print("Periodic heartbeat execution: PASS")

        finally:

            heartbeat.stop()

        assert not heartbeat.thread.is_alive()

        print("Heartbeat thread shutdown: PASS")

    with patch(
        __name__ + ".update_worker_heartbeat",
        return_value=False
    ):

        heartbeat = WorkerHeartbeat(
            "EXPIRED-TEST",
            "expired-token",
            interval=0.05
        )

        heartbeat.start()

        try:

            assert heartbeat.ownership_lost.wait(3)
            assert not heartbeat.is_valid()

            print("Lost worker ownership detection: PASS")

        finally:

            heartbeat.stop()

    with patch(
        __name__ + ".update_worker_heartbeat",
        side_effect=RuntimeError("Synthetic database error")
    ):

        heartbeat = WorkerHeartbeat(
            "ERROR-TEST",
            "test-token",
            interval=0.05
        )

        heartbeat.start()

        try:

            assert heartbeat.ownership_lost.wait(3)
            assert not heartbeat.is_valid()

            print("Heartbeat failure handling: PASS")

        finally:

            heartbeat.stop()


def test_investigation_worker():

    print(
        "Testing FraudShield Investigation Worker...\n"
    )

    initialize_job_table()

    test_heartbeat()

    call_id = (
        f"HEARTBEAT-WORKER-TEST-{uuid4().hex[:12]}"
    )

    sample_transcript = """
    Customer: I noticed an unauthorized UPI
    transaction of 5000 rupees ten minutes ago.

    Agent: Have you contacted your bank?

    Customer: No, I have not contacted my bank.

    Agent: Please contact your bank immediately.

    Customer: I need help with this fraud.

    Agent: This is a simulated banking assistance
    system. No complaint has been registered.
    """

    save_call_record(
        call_id=call_id,
        transcript=sample_transcript,
        preferred_language="English",
        duration_seconds=120
    )

    print("Synthetic call record creation: PASS")

    enqueue_investigation(call_id)

    job = get_investigation_job(call_id)

    assert job["status"] == "Pending"

    print("Investigation job enqueue: PASS")

    print("\nStarting background investigation...\n")

    result = process_next_job(call_id)

    assert result is not None
    assert result["status"] == "Completed", result

    print("\nBackground job execution: PASS")

    assert result["fraud_category"] == "UPI Fraud"

    print("Fraud classification: PASS")

    assert result["transaction_amount"] == 5000.0

    print("Transaction amount extraction: PASS")

    assert result["risk_level"] == "High"

    print("Risk assessment: PASS")

    assert result["result_saved"] is True

    print("Automatic result storage: PASS")

    job = get_investigation_job(call_id)

    assert job["status"] == "Completed"
    assert job["attempt_count"] == 1
    assert job["completed_at"] is not None

    print("Job completion status: PASS")

    record = get_investigation_result(call_id)

    assert record is not None
    assert record["fraud_category"] == "UPI Fraud"

    print("Persistent investigation result: PASS")

    duplicate = process_next_job(call_id)

    assert duplicate is None

    print("Completed job reprocessing prevention: PASS")

    enqueue_investigation(call_id)

    job = get_investigation_job(call_id)

    assert job["status"] == "Completed"

    print("Duplicate enqueue protection: PASS")

    failed_call_id = (
        f"HEARTBEAT-FAILED-TEST-{uuid4().hex[:12]}"
    )

    save_call_record(
        call_id=failed_call_id
    )

    enqueue_investigation(failed_call_id)

    failed_result = process_next_job(
        failed_call_id
    )

    assert failed_result["status"] == "Failed"

    print("Missing transcript failure handling: PASS")

    failed_job = get_investigation_job(
        failed_call_id
    )

    assert failed_job["status"] == "Failed"
    assert failed_job["attempt_count"] == 1

    print("Failed job status persistence: PASS")

    print("\n" + "=" * 60)
    print("INVESTIGATION WORKER RESULT")
    print("=" * 60)

    print(json.dumps(result, indent=4))

    print(f"\nCompleted Test Call ID: {call_id}")
    print(f"Failed Test Call ID: {failed_call_id}")

    print(
        "\nInvestigation Worker testing "
        "completed successfully!"
    )


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="FraudShield Investigation Worker"
    )

    parser.add_argument(
        "--test",
        action="store_true",
        help="Run investigation worker tests."
    )

    args = parser.parse_args()

    if args.test:

        test_investigation_worker()

    else:

        run_worker()
