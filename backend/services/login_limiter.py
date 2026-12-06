from collections import deque
from contextlib import contextmanager
from threading import Lock, BoundedSemaphore
from time import monotonic
from math import ceil

from fastapi import HTTPException


WINDOW_SECONDS = 300
MAX_ATTEMPTS = 5
MAX_GLOBAL_ATTEMPTS = 100
MAX_CONCURRENT = 2

_attempts = {}
_global_attempts = deque()
_lock = Lock()
_slots = BoundedSemaphore(MAX_CONCURRENT)


def rate_limit_error(retry_after):
    return HTTPException(
        status_code=429,
        detail="Too many login attempts. Please try again later.",
        headers={
            "Retry-After": str(max(1, ceil(retry_after)))
        }
    )


@contextmanager
def login_guard(email):
    key = email.strip().casefold()

    if not _slots.acquire(blocking=False):
        raise rate_limit_error(3)

    try:
        with _lock:
            now = monotonic()
            cutoff = now - WINDOW_SECONDS

            for existing_key in list(_attempts):
                history = _attempts[existing_key]

                while history and history[0] <= cutoff:
                    history.popleft()

                if not history:
                    del _attempts[existing_key]

            while (
                _global_attempts
                and _global_attempts[0] <= cutoff
            ):
                _global_attempts.popleft()

            if len(_global_attempts) >= MAX_GLOBAL_ATTEMPTS:
                raise rate_limit_error(
                    _global_attempts[0] + WINDOW_SECONDS - now
                )

            history = _attempts.setdefault(key, deque())

            if len(history) >= MAX_ATTEMPTS:
                raise rate_limit_error(
                    history[0] + WINDOW_SECONDS - now
                )

            history.append(now)
            _global_attempts.append(now)

        yield

    finally:
        _slots.release()
