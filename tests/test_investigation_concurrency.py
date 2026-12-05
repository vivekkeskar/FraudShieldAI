from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest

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


@pytest.fixture(scope="module", autouse=True)
def setup_database():

    initialize_job_table()


@pytest.fixture
def test_call_id():

    call_id = f"CONCURRENT-TEST-{uuid4().hex[:12]}"

    save_call_record(call_id=call_id)

    return call_id


def test_concurrent_job_creation(test_call_id):

    worker_count = 5

    barrier = Barrier(worker_count, timeout=15)

    def enqueue_job():

        barrier.wait()

        return enqueue_investigation(test_call_id)

    with ThreadPoolExecutor(
        max_workers=worker_count
    ) as executor:

        futures = [
            executor.submit(enqueue_job)
            for _ in range(worker_count)
        ]

        results = [
            future.result()
            for future in futures
        ]

    assert all(
        result["queued"]
        for result in results
    )

    job = get_investigation_job(test_call_id)

    assert job is not None
    assert job["status"] == "Pending"
    assert job["attempt_count"] == 0


def test_concurrent_job_claiming(test_call_id):

    enqueue_investigation(test_call_id)

    worker_count = 5

    barrier = Barrier(worker_count, timeout=15)

    def claim_job():

        barrier.wait()

        return claim_investigation_job(
            test_call_id
        )

    with ThreadPoolExecutor(
        max_workers=worker_count
    ) as executor:

        futures = [
            executor.submit(claim_job)
            for _ in range(worker_count)
        ]

        results = [
            future.result()
            for future in futures
        ]

    successful_claims = [
        result
        for result in results
        if result is not None
    ]

    assert len(successful_claims) == 1

    claimed = successful_claims[0]

    assert claimed["status"] == "Processing"
    assert claimed["attempt_count"] == 1

    job = get_investigation_job(test_call_id)

    assert job["worker_token"] == claimed["worker_token"]
    assert job["attempt_count"] == 1

    assert mark_job_failed(
        test_call_id,
        claimed["worker_token"]
    )


def test_concurrent_retry_claiming(test_call_id):

    enqueue_investigation(test_call_id)

    first_claim = claim_investigation_job(
        test_call_id
    )

    assert first_claim is not None

    assert mark_job_failed(
        test_call_id,
        first_claim["worker_token"]
    )

    worker_count = 5

    barrier = Barrier(worker_count, timeout=15)

    def retry_job():

        barrier.wait()

        return claim_investigation_job(
            test_call_id
        )

    with ThreadPoolExecutor(
        max_workers=worker_count
    ) as executor:

        futures = [
            executor.submit(retry_job)
            for _ in range(worker_count)
        ]

        results = [
            future.result()
            for future in futures
        ]

    successful_claims = [
        result
        for result in results
        if result is not None
    ]

    assert len(successful_claims) == 1

    retry = successful_claims[0]

    assert retry["attempt_count"] == 2

    assert (
        retry["worker_token"]
        != first_claim["worker_token"]
    )

    assert mark_job_failed(
        test_call_id,
        first_claim["worker_token"]
    ) is False

    assert mark_job_failed(
        test_call_id,
        retry["worker_token"]
    ) is True


def test_invalid_worker_token(test_call_id):

    enqueue_investigation(test_call_id)

    claimed = claim_investigation_job(
        test_call_id
    )

    assert claimed is not None

    updated = mark_job_failed(
        test_call_id,
        "invalid-worker-token"
    )

    assert updated is False

    job = get_investigation_job(test_call_id)

    assert job["status"] == "Processing"

    assert mark_job_failed(
        test_call_id,
        claimed["worker_token"]
    )


def test_independent_job_claiming():

    call_ids = [
        f"CONCURRENT-INDEPENDENT-{uuid4().hex[:12]}"
        for _ in range(5)
    ]

    for call_id in call_ids:

        save_call_record(call_id=call_id)

        enqueue_investigation(call_id)

    barrier = Barrier(len(call_ids), timeout=15)

    def claim_job(call_id):

        barrier.wait()

        return claim_investigation_job(call_id)

    with ThreadPoolExecutor(
        max_workers=5
    ) as executor:

        results = list(
            executor.map(claim_job, call_ids)
        )

    assert all(
        result is not None
        for result in results
    )

    tokens = {
        result["worker_token"]
        for result in results
    }

    assert len(tokens) == 5

    for result in results:

        assert result["attempt_count"] == 1

        assert mark_job_failed(
            result["call_id"],
            result["worker_token"]
        )