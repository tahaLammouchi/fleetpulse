import os

# ---------------------------------------------------------------------------
# Test environment variables — must be set BEFORE any app.* import so that
# pydantic-settings can validate Settings() at module level in app.config.
# ---------------------------------------------------------------------------
os.environ.setdefault("RABBITMQ_URL", "amqp://test:test@localhost:5672/")
os.environ.setdefault("ANOMALY_SCORES_EXCHANGE", "test.anomaly.scores")
os.environ.setdefault("ANOMALY_SCORES_QUEUE", "test.anomaly.scores.queue")
os.environ.setdefault("ANOMALY_SCORES_DLX", "test.anomaly-scores.dlx")
os.environ.setdefault("ANOMALY_SCORES_DLQ", "test.anomaly.scores.dlq")
os.environ.setdefault("ALERTS_EXCHANGE", "test.alerts")
os.environ.setdefault("ALERTS_DLX", "test.alerts.dlx")
os.environ.setdefault("FLEET_API_URL", "http://localhost:8090")
os.environ.setdefault("KEYCLOAK_URL", "http://localhost:8081")
os.environ.setdefault("KEYCLOAK_REALM", "fleetpulse")
os.environ.setdefault("KEYCLOAK_CLIENT_ID", "test-client")
os.environ.setdefault("KEYCLOAK_CLIENT_SECRET", "test-secret")
os.environ.setdefault("THRESHOLD_CACHE_TTL_SECONDS", "300")
os.environ.setdefault("CRITICAL_SEVERITY_DELTA", "0.15")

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
