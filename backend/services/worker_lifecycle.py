import asyncio
import logging
import os

from contextlib import asynccontextmanager
from threading import Event, Thread

from backend.services.investigation_worker import run_worker

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):

    enabled = (
        os.getenv(
            "ENABLE_BACKGROUND_WORKER", "false"
        ).lower() == "true"
    )

    if not enabled:
        yield
        return

    shutdown_event = Event()

    def worker_target():
        try:
            run_worker(shutdown_event=shutdown_event)
        except Exception:
            logger.exception("Background worker stopped unexpectedly.")

    worker = Thread(
        target=worker_target,
        name="fraudshield-investigation-worker",
        daemon=True
    )

    app.state.investigation_worker = worker

    worker.start()

    logger.info("Embedded investigation worker launched.")

    try:
        yield

    finally:
        shutdown_event.set()

        await asyncio.to_thread(worker.join, 20)

        if worker.is_alive():
            logger.warning(
                "Worker shutdown timeout. "
                "Unfinished jobs require lease recovery."
            )
        else:
            logger.info("Background worker stopped.")
