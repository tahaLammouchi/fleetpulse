import os

# ---------------------------------------------------------------------------
# Test environment variables — must be set BEFORE any app.* import so that
# pydantic-settings can validate Settings() at module level in app.config.
# ---------------------------------------------------------------------------
os.environ.setdefault("RABBITMQ_URL", "amqp://test:test@localhost:5672/")
os.environ.setdefault("ALERTS_EXCHANGE", "test.alerts")
os.environ.setdefault("ALERTS_QUEUE", "test.alerts.queue")
os.environ.setdefault("ALERTS_DLX", "test.alerts.dlx")
os.environ.setdefault("ALERTS_DLQ", "test.alerts.dlq")
os.environ.setdefault("FLEET_API_URL", "http://localhost:8090")
os.environ.setdefault("KEYCLOAK_URL", "http://localhost:8081")
os.environ.setdefault("KEYCLOAK_REALM", "fleetpulse")
os.environ.setdefault("KEYCLOAK_CLIENT_ID", "test-client")
os.environ.setdefault("KEYCLOAK_CLIENT_SECRET", "test-secret")
os.environ.setdefault("SMTP_HOST", "localhost")
os.environ.setdefault("SMTP_PORT", "1025")
os.environ.setdefault("SMTP_USERNAME", "test")
os.environ.setdefault("SMTP_PASSWORD", "test")
os.environ.setdefault("SMTP_USE_TLS", "false")
os.environ.setdefault("EMAIL_FROM_ADDRESS", "test@fleetpulse.local")
os.environ.setdefault("EMAIL_FROM_NAME", "FleetPulse Test")
os.environ.setdefault("FRONTEND_BASE_URL", "http://localhost:3000")

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
