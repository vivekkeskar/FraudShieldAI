import os
import pytest


def pytest_sessionstart(session):
    if os.getenv("DB_NAME") != "fraudshield_test_db":
        pytest.exit(
            "Safety guard: Use DB_NAME=fraudshield_test_db",
            returncode=1
        )
