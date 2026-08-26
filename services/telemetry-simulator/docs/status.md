# Telemetry Simulator — Project Status

> Last updated: 2026-08-26

## Overview

The Telemetry Simulator generates synthetic telemetry data to feed the FleetPulse pipeline. It is the first stage in the pipeline (port 8005) and has no upstream dependency.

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
| pydantic-settings | ==2.3.0 | Active |
| httpx | ==0.27.0 | Active (HTTP telemetry posting to ingestion) |
| pytest | ==8.2.0 | Active (29 tests, all green) |
| pytest-asyncio | (unpinned) | Active |

**Note:** No RabbitMQ library is listed — this service pushes telemetry via HTTP to ingestion, not via AMQP.

---

## Application Structure

| File | Status | Notes |
|------|--------|-------|
| `app/main.py` | ✅ Present | FastAPI app with lifespan: fetches vehicles from Fleet API on startup, runs `run_simulation` as background task. Title correctly set to "Telemetry Simulator" |
| `app/health.py` | ✅ Present | `/healthz` and `/readyz` endpoints |
| `app/config.py` | ✅ Present | Pydantic Settings with Fleet API + Keycloak config |
| `app/profiles.py` | ✅ Present | Vehicle profiles (VAN, TRUCK, CAR), weather profiles, sensor modifiers, anomaly types, telemetry generation logic (547 lines) |
| `app/generator.py` | ✅ Present | `run_simulation()`: loop that generates normal/anomaly readings per vehicle and POSTs them to ingestion (435 lines) |
| `app/schemas.py` | ❌ Empty | No Pydantic models (schemas validated by ingestion service) |
| `app/consumer.py` | — | Not applicable (pipeline source — no upstream consumer) |
| `app/publisher.py` | — | Not applicable (uses HTTP POST to ingestion, not AMQP) |
| `app/__init__.py` | ✅ Present | Package marker |
| `Dockerfile` | ❌ Empty | No container build instructions |
| `requirements.txt` | ✅ Present | 6 dependencies (no RabbitMQ client) |
| `pytest.ini` | ✅ Present | `asyncio_mode=strict`, `asyncio_default_fixture_loop_scope=function` |
| `tests/conftest.py` | ✅ Present | Lifespan mocking (`run_simulation`, `fetch_vehicles`, `get_service_token`) |
| `.env.example` | ✅ Present | Template for env vars |
| `README.md` | ✅ Present | Basic run/test instructions |

---

## Tests

29 tests passing across 2 test files.

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `tests/test_health.py` | 2 | `/healthz`, `/readyz` endpoints |
| `tests/test_profiles.py` | 27 | `clamp()` (range, boundaries), `get_weather_modifiers()` (normal/hot/cold/unknown), `infer_weather_type()` (storm/rainy/hot/cold/normal), `initial_mileage_for()` (valid types, unknown raises), `generate_environment()` (initial, evolution, road condition), `generate_normal_reading()` (valid van/truck/car, unknown raises, sensors+environment fields present), `generate_anomaly_reading()` (returns anomaly_type, valid structure, all anomaly types producible) |

---

## What's Done

- FastAPI application boots with lifespan: fetches active vehicles from Fleet API via Keycloak `client_credentials`, starts background simulation task
- **Telemetry generation** — `profiles.py` + `generator.py` produce synthetic readings for VAN/TRUCK/CAR vehicles with realistic sensor data, weather conditions, and mileage evolution
- **Anomaly injection** — configurable `ANOMALY_RATE` (default 3%) injects synthetic anomalies across all anomaly types
- **HTTP posting** — generated readings are POSTed to ingestion service via `httpx`
- **Keycloak auth** — OAuth2 `client_credentials` flow for Fleet API authentication
- **Pydantic models** — sensor/environment validation delegated to ingestion; this service focuses on data generation
- **Test suite** — 29 tests passing (profiles generation logic, health)
- **pytest.ini** configured with `asyncio_mode=strict` and `asyncio_default_fixture_loop_scope=function`
- CI workflow configured (`telemetry-simulator-ci.yml`) with ruff linting and pytest

## What's Not Done

- **Dockerfile** — empty, no container build steps
- **`/readyz`** — returns `{"status": "ready"}` unconditionally; Fleet API connectivity check not implemented
- **`schemas.py` is empty** — no Pydantic models (validation handled by ingestion)

---

## Known Issues

1. **`/readyz` is a stub** — has a TODO comment (`# à compléter : vérifier connexion RabbitMQ`) but no actual check.
2. **Dockerfile is empty** — no container build instructions.
