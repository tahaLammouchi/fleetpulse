import os

# ---------------------------------------------------------------------------
# Test environment variables — must be set BEFORE any app.* import so that
# pydantic-settings can validate Settings() at module level in app.config.
# ---------------------------------------------------------------------------
os.environ.setdefault("RABBITMQ_USER", "test")
os.environ.setdefault("RABBITMQ_PASSWORD", "test")

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with (
        patch("app.main.start_consumer", new_callable=AsyncMock),
        TestClient(app) as c,
    ):
        yield c
