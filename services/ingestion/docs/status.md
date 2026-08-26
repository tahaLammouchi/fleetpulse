# Ingestion Service — Project Status

> Last updated: 2026-08-26

## Overview

The Ingestion Service receives and validates telemetry data from the Telemetry Simulator. It is the second stage in the FleetPulse pipeline (port 8001).

```
telemetry-simulator → ingestion → ml-inference → alerting → notification
```

---

## Tech Stack

| Component | Version | Status |
|---|---|---|
| Python | 3.12 | Ready |
| FastAPI | ==0.111.0 | Ready |
| uvicorn | ==0.30.0 | Ready |
| aio-pika | ==9.4.0 | Wired (publisher only) |
| pydantic-settings | ==2.3.0 | Active |
| jsonschema | ==4.22.0 | Active |
| pytest | ==8.2.0 | Active (31 tests, all green) |
| pytest-asyncio | (unpinned) | Active |
| httpx | ==0.27.0 | Active (test client) |

---

## Application Structure

| File | Status | Notes |
|------|--------|-------|
| `app/main.py` | ✅ Present | FastAPI app, includes health router, `POST /ingest` endpoint, `GET /` root endpoint |
| `app/health.py` | ✅ Present | `/healthz` and `/readyz` endpoints |
| `app/config.py` | ✅ Present | Pydantic Settings with RabbitMQ defaults |
| `app/schemas.py` | ✅ Present | `Environment`, `Sensors`, `TelemetryEvent` Pydantic models loaded from `telemetry.schema.json` |
| `app/publisher.py` | ✅ Present | Publishes `TelemetryEvent` messages to RabbitMQ exchange via `aio_pika` |
| `app/consumer.py` | ❌ Empty | No RabbitMQ consumer logic |
| `app/__init__.py` | ✅ Present | Package marker |
| `Dockerfile` | ❌ Empty | No container build instructions |
| `requirements.txt` | ✅ Present | 8 dependencies (aio-pika, jsonschema, pytest, pytest-asyncio, httpx) |
| `pytest.ini` | ✅ Present | `asyncio_mode=strict`, `asyncio_default_fixture_loop_scope=function` |
| `.env.example` | ✅ Present | Template for env vars |
| `README.md` | ✅ Present | Basic run/test instructions |

---

## Tests

31 tests passing across 3 test files.

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `tests/test_health.py` | 1 | `/healthz` endpoint |
| `tests/test_schemas.py` | 20 | All Pydantic models: `Environment` (humidity boundaries, wind speed, extra fields), `Sensors` (oil level, vibration, speed, RPM, fuel, brake wear), `TelemetryEvent` (valid, mileage, anomaly_type, extra fields, missing vehicle_id) |
| `tests/test_ingest.py` | 10 | `POST /ingest` endpoint: valid payload, missing fields (vehicle_id, environment, sensors), invalid ranges (vibration, oil_level, humidity), extra fields rejected |

---

## What's Done

- FastAPI application boots and serves `/healthz`, `/readyz`, `/`, and `POST /ingest` endpoints
- Pydantic Settings model reads from `.env` (RabbitMQ host/port, service name)
- **RabbitMQ publisher** — publishes `TelemetryEvent` to RabbitMQ exchange via `aio_pika`
- **Pydantic models** — `Environment`, `Sensors`, `TelemetryEvent` with strict validation (ranges, extra fields forbidden)
- **Input validation** — `POST /ingest` rejects missing fields, negative values, out-of-range humidity/oil levels, extra fields
- **Test suite** — 31 tests passing (schemas, ingest endpoint, health)
- **pytest.ini** configured with `asyncio_mode=strict` and `asyncio_default_fixture_loop_scope=function`

## What's Not Done

- **RabbitMQ consumer** — `consumer.py` is an empty stub (not needed for this service's current role)
- **Dockerfile** — empty, no container build steps
- **`/readyz`** — returns `{"status": "ready"}` unconditionally; RabbitMQ check not implemented
- **CI workflow** — `ingestion-ci.yml` is empty (0 bytes)

---

## Known Issues

1. **`/readyz` is a stub** — has a TODO comment (`# à compléter : vérifier connexion RabbitMQ`) but no actual check.
2. **Dockerfile is empty** — no container build instructions.
3. **CI workflow is empty** — `ingestion-ci.yml` has 0 bytes.
