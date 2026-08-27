import os

# ---------------------------------------------------------------------------
# Test environment variables — must be set BEFORE any app.* import so that
# pydantic-settings can validate Settings() at module level in app.config.
# ---------------------------------------------------------------------------
os.environ.setdefault("FLEET_API_URL", "http://localhost:8090")
os.environ.setdefault("INGESTION_URL", "http://localhost:8001")
os.environ.setdefault("KEYCLOAK_URL", "http://localhost:8081")
os.environ.setdefault("KEYCLOAK_REALM", "fleetpulse")
os.environ.setdefault("KEYCLOAK_CLIENT_ID", "test-client")
os.environ.setdefault("KEYCLOAK_CLIENT_SECRET", "test-secret")
os.environ.setdefault("INTERVAL_SECONDS", "20")

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with (
        patch("app.main.fetch_vehicles", new_callable=AsyncMock, return_value=[]),
        TestClient(app) as c,
    ):
        yield c
