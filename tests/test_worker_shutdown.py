import os
import signal

import pytest

from backend.services import investigation_worker as worker


@pytest.mark.parametrize(
    "shutdown_signal",
    [signal.SIGINT, signal.SIGTERM]
)
def test_shutdown_during_active_job(
    monkeypatch,
    shutdown_signal
):

    events = []

    monkeypatch.setattr(
        worker,
        "initialize_job_table",
        lambda: None
    )

    monkeypatch.setattr(
        worker,
        "recover_stale_jobs",
        lambda: {
            "recovered_jobs": 0,
            "completed_jobs": 0
        }
    )

    def process_job():

        events.append("started")

        os.kill(
            os.getpid(),
            shutdown_signal
        )

        events.append("completed")

        return {
            "status": "Completed"
        }

    monkeypatch.setattr(
        worker,
        "process_next_job",
        process_job
    )

    worker.run_worker()

    assert events == [
        "started",
        "completed"
    ]


def test_shutdown_before_job_claim(monkeypatch):

    claimed_jobs = []

    monkeypatch.setattr(
        worker,
        "initialize_job_table",
        lambda: None
    )

    def recover():

        os.kill(
            os.getpid(),
            signal.SIGTERM
        )

        return {
            "recovered_jobs": 0,
            "completed_jobs": 0
        }

    monkeypatch.setattr(
        worker,
        "recover_stale_jobs",
        recover
    )

    monkeypatch.setattr(
        worker,
        "process_next_job",
        lambda: claimed_jobs.append(True)
    )

    worker.run_worker()

    assert claimed_jobs == []


def test_signal_handlers_restored(monkeypatch):

    previous_sigint = signal.getsignal(
        signal.SIGINT
    )

    previous_sigterm = signal.getsignal(
        signal.SIGTERM
    )

    monkeypatch.setattr(
        worker,
        "initialize_job_table",
        lambda: None
    )

    def recover():

        os.kill(
            os.getpid(),
            signal.SIGINT
        )

        return {
            "recovered_jobs": 0,
            "completed_jobs": 0
        }

    monkeypatch.setattr(
        worker,
        "recover_stale_jobs",
        recover
    )

    worker.run_worker()

    assert signal.getsignal(
        signal.SIGINT
    ) == previous_sigint

    assert signal.getsignal(
        signal.SIGTERM
    ) == previous_sigterm
