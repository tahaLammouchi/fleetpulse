# Notification Service — Project Status

> Last updated: 2026-08-26

## Overview

The Notification Service sends notifications (email) based on alert events received from the Alerting Service. It is the final stage in the FleetPulse pipeline (port 8004).

```
telemetry-simulator → ingestion → ml-inference → alerting → notification
```

---

## Tech Stack

| Component | Version | Status |
|---|---|---|
| Python | 3.12 | Ready |
| FastAPI | (unpinned) | Ready |
| uvicorn | (unpinned) | Ready |
| aio-pika | ==9.4.0 | Wired (consumer only) |
| httpx | ==0.27.0 | Active (fleet-api, history, auth clients) |
| tenacity | ==8.3.0 | Active (retry logic on HTTP clients) |
| aiosmtplib | ==3.0.1 | Active (async email sending) |
| jinja2 | ==3.1.4 | Active (HTML email templates) |
| pydantic-settings | (unpinned) | Active |
| pytest | (unpinned) | Active (22 tests, all green) |
| pytest-asyncio | (unpinned) | Active |

---

## Application Structure

| File | Status | Notes |
|------|--------|-------|
| `app/main.py` | ✅ Present | FastAPI app with lifespan (consumer start), includes health router, `GET /` root endpoint |
| `app/health.py` | ✅ Present | `/healthz` and `/readyz` endpoints |
| `app/config.py` | ✅ Present | Pydantic Settings with RabbitMQ + SMTP defaults |
| `app/schemas.py` | ✅ Present | `AlertEvent`, `VehicleDetail`, `ManagerContact`, `CreateNotificationHistoryRequest`, `NotificationHistoryResponse` |
| `app/consumer.py` | ✅ Present | Consumes `AlertEvent`, resolves vehicle + fleet manager via Fleet API, sends email, records notification history |
| `app/email_sender.py` | ✅ Present | Renders Jinja2 HTML email template and sends via `aiosmtplib` |
| `app/fleet_api_client.py` | ✅ Present | HTTP clients to `GET /api/vehicles/{id}` and `GET /api/fleets/{id}` from Fleet API, with retry |
| `app/history_publisher.py` | ✅ Present | HTTP client to `POST /api/notifications-history` on Fleet API, with retry |
| `app/auth_client.py` | ✅ Present | Keycloak OAuth2 `client_credentials` flow with token caching |
| `app/publisher.py` | — | Not applicable (pipeline sink — no downstream messaging) |
| `app/__init__.py` | ✅ Present | Package marker |
| `Dockerfile` | ❌ Empty | No container build instructions |
| `requirements.txt` | ✅ Present | 9 dependencies |
| `pytest.ini` | ✅ Present | `asyncio_mode=strict`, `asyncio_default_fixture_loop_scope=function` |
| `tests/conftest.py` | ✅ Present | `TestClient` fixture for FastAPI app |
| `.env.example` | ✅ Present | Template for env vars |
| `README.md` | ✅ Present | Basic run/test instructions |

---

## Tests

22 tests passing across 3 test files.

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `tests/test_health.py` | 3 | `/healthz`, `/readyz`, `/` root endpoint |
| `tests/test_schemas.py` | 12 | All Pydantic models: `AlertEvent` (warning/critical, invalid severity, extra fields), `VehicleDetail`, `ManagerContact`, `CreateNotificationHistoryRequest` (sent/failed, invalid channel/status), `NotificationHistoryResponse` |
| `tests/test_email_template.py` | 7 | Jinja2 template rendering: contains manager name, license plate, fleet name, anomaly score, severity (warning/critical), dashboard URL |

---

## What's Done

- FastAPI application boots with lifespan (starts consumer on startup), serves `/healthz`, `/readyz`, and `/` endpoints
- Pydantic Settings model reads from `.env` (RabbitMQ, SMTP, Fleet API host)
- **RabbitMQ consumer** — consumes `AlertEvent` from `alert-event.created`, resolves vehicle details and fleet manager via Fleet API, sends email notification, records notification history via Fleet API
- **Email sender** — renders Jinja2 HTML template with alert context, sends via `aiosmtplib`
- **Fleet API clients** — `GET /api/vehicles/{id}`, `GET /api/fleets/{id}`, `POST /api/notifications-history` with retry (tenacity)
- **Keycloak auth** — OAuth2 `client_credentials` flow with token caching for Fleet API calls
- **Pydantic models** — `AlertEvent`, `VehicleDetail`, `ManagerContact`, `CreateNotificationHistoryRequest`, `NotificationHistoryResponse`
- **Test suite** — 22 tests passing (schemas, email template, health)
- **pytest.ini** configured with `asyncio_mode=strict` and `asyncio_default_fixture_loop_scope=function`
- CI workflow configured (`notification-ci.yml`) with ruff linting and pytest

## What's Not Done

- **Dockerfile** — empty, no container build steps
- **`/readyz`** — returns `{"status": "ready"}` unconditionally; RabbitMQ/SMTP check not implemented

---

## Known Issues

1. **Copy-paste title bug** — `main.py` uses `title="Ingestion Service"` instead of `title="Notification Service"`.
2. **`/readyz` is a stub** — has a TODO comment (`# à compléter : vérifier connexion RabbitMQ`) but no actual check.
3. **Dockerfile is empty** — no container build instructions.
