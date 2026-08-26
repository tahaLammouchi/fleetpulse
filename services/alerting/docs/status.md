# Alerting Service — Project Status

> Last updated: 2026-08-26

## Overview

The Alerting Service generates alerts based on anomaly scores received from the ML-Inference service. It is the fourth stage in the FleetPulse pipeline (port 8003).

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
| aio-pika | ==9.4.0 | Wired (consumer + publisher) |
| httpx | ==0.27.0 | Active (alert/threshold/vehicle/auth clients) |
| tenacity | ==8.3.0 | Active (retry logic on HTTP clients) |
| pydantic-settings | (unpinned) | Active |
| pytest | (unpinned) | Active (31 tests, all green) |
| pytest-asyncio | (unpinned) | Active |

---

## Application Structure

| File | Status | Notes |
|------|--------|-------|
| `app/main.py` | ✅ Present | FastAPI app, includes health router, `GET /` root endpoint |
| `app/health.py` | ✅ Present | `/healthz` and `/readyz` endpoints |
| `app/config.py` | ✅ Present | Pydantic Settings with RabbitMQ defaults |
| `app/schemas.py` | ✅ Present | `AnomalyScoreEvent`, `AlertThresholdResponse`, `CreateAlertRequest`, `AlertResponse`, `AlertCreateResult`, `AlertEvent` |
| `app/messaging/consumer.py` | ✅ Present | Full RabbitMQ consumer: decodes JSON, resolves vehicle type, fetches threshold, compares score, creates/updates alert via Fleet API, publishes `AlertEvent` if newly created |
| `app/messaging/publisher.py` | ✅ Present | Publishes `AlertEvent` messages to RabbitMQ exchange with severity logic (warning/critical) |
| `app/alert_client.py` | ✅ Present | HTTP client to `POST /api/alerts` on Fleet API, returns `AlertCreateResult` (`created` flag), with retry + `DuplicateAlertError` handling |
| `app/threshold_client.py` | ✅ Present | `ThresholdCache` + HTTP client to `GET /api/alert-thresholds` from Fleet API, with TTL-based cache and retry |
| `app/vehicle_client.py` | ✅ Present | HTTP client to `GET /api/vehicles/{id}` from Fleet API, with in-memory cache and retry |
| `app/auth_client.py` | ✅ Present | Keycloak OAuth2 `client_credentials` flow with token caching |
| `app/__init__.py` | ✅ Present | Package marker |
| `Dockerfile` | ❌ Empty | No container build instructions |
| `requirements.txt` | ✅ Present | 8 dependencies |
| `pytest.ini` | ✅ Present | `asyncio_mode=strict`, `asyncio_default_fixture_loop_scope=function` |
| `tests/conftest.py` | ✅ Present | Lifespan mocking (`start_consumer`, `fetch_vehicles`) |
| `.env.example` | ✅ Present | Template for env vars |
| `README.md` | ✅ Present | Basic run/test instructions |

---

## Tests

31 tests passing across 5 test files.

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `tests/test_health.py` | 3 | `/healthz`, `/readyz`, `/` root endpoint |
| `tests/test_schemas.py` | 12 | All Pydantic models: `AnomalyScoreEvent`, `CreateAlertRequest`, `AlertResponse`, `AlertThresholdResponse`, `AlertEvent`, `AlertCreateResult` (validation, boundaries, extra fields forbidden) |
| `tests/test_alert_client.py` | 4 | `create_alert()`: 201 → `created=True`, 200 → `created=False`, 409 → `DuplicateAlertError`, 500 → `HTTPStatusError` |
| `tests/test_consumer.py` | 4 | `on_anomaly_score_message()`: create alert + publish, update existing alert, duplicate alert suppression, score below threshold |
| `tests/test_publisher.py` | 4 | Severity logic: critical above threshold+delta, at boundary, warning below, at threshold |

---

## What's Done

- FastAPI application boots and serves `/healthz`, `/readyz`, and `/` endpoints
- Pydantic Settings model reads from `.env` (RabbitMQ host/port, service name)
- **RabbitMQ consumer** — consumes `AnomalyScoreEvent` from `anomaly-score.created`, resolves vehicle type, fetches threshold, evaluates score, creates/updates alerts via Fleet API
- **RabbitMQ publisher** — publishes `AlertEvent` to `alert-event.created` with severity logic
- **HTTP clients** — `alert_client`, `threshold_client`, `vehicle_client`, `auth_client` with retry (tenacity) and caching
- **Pydantic models** — `AnomalyScoreEvent`, `CreateAlertRequest`, `AlertResponse`, `AlertCreateResult`, `AlertEvent`, `AlertThresholdResponse`
- **Bug fix** — `AlertCreateResult` model added; `alert_client` returns `created=True` on 201 and `created=False` on 200 (previously parsed raw dict which could not distinguish)
- **Test suite** — 31 tests passing (schemas, alert_client, consumer, publisher, health)
- **pytest.ini** configured with `asyncio_mode=strict` and `asyncio_default_fixture_loop_scope=function`
- CI workflow configured (`alerting-ci.yml`) with ruff linting and pytest

## What's Not Done

- **Dockerfile** — empty, no container build steps
- **`/readyz`** — returns `{"status": "ready"}` unconditionally; RabbitMQ check not implemented

---

## Known Issues

1. **`/readyz` is a stub** — has a TODO comment (`# à compléter : vérifier connexion RabbitMQ`) but no actual check.
2. **Dockerfile is empty** — no container build instructions.
