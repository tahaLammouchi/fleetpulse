# FleetPulse — Global Project Status

> Last updated: 2026-08-26

## Architecture Overview

FleetPulse is a fleet monitoring platform composed of **6 microservices** connected via RabbitMQ:

```
telemetry-simulator (:8005) → ingestion (:8001) → ml-inference (:8002) → alerting (:8003) → notification (:8004)
                                                                                              ↘ fleet-api (:8090, Java)
```

| Service | Language | Port | Role |
|---------|----------|------|------|
| telemetry-simulator | Python 3.12 / FastAPI | 8005 | Generates synthetic telemetry data (pipeline source) |
| ingestion | Python 3.12 / FastAPI | 8001 | Receives and validates telemetry data |
| ml-inference | Python 3.12 / FastAPI | 8002 | Computes anomaly scores |
| alerting | Python 3.12 / FastAPI | 8003 | Generates alerts based on anomaly scores |
| notification | Python 3.12 / FastAPI | 8004 | Sends email notifications (pipeline sink) |
| fleet-api | Java 21 / Spring Boot 4 | 8090 | REST API for fleet management |

---

## Infrastructure

All services run via `docker-compose up -d` at the repo root:

| Service | Image | Port(s) | Purpose |
|---------|-------|---------|---------|
| PostgreSQL | timescale/timescaledb:latest-pg16 | 5432 | Primary database + time-series |
| RabbitMQ | rabbitmq:3.13-management | 5672 (AMQP), 15672 (UI) | Inter-service messaging |
| Keycloak | quay.io/keycloak/keycloak:25.0 | 8081 | Authentication / JWT issuer |

Default credentials: `fleetpulse` / `fleetpulse` (dev only).

---

## Shared Contracts

All inter-service message formats are defined as JSON Schemas in `contracts/`:

| Schema File | Loaded By | Status |
|---|---|---|
| `contracts/telemetry.schema.json` | ingestion | Present |
| `contracts/anomaly-score.schema.json` | ml-inference | Present |
| `contracts/alert-event.schema.json` | alerting | Present |

---

## CI Pipeline

| Service | CI File | Status | Notes |
|---------|---------|--------|-------|
| fleet-api | `fleet-api-ci.yml` | Configured | JDK 21, Maven, Checkstyle, spins up TimescaleDB for tests |
| ingestion | `ingestion-ci.yml` | **Empty (0 bytes)** | No CI workflow defined |
| ml-inference | `ml-inference-ci.yml` | Configured | Python 3.12, ruff, pytest (uses tabs) |
| alerting | `alerting-ci.yml` | Configured | Python 3.12, ruff, pytest (uses spaces) |
| notification | `notification-ci.yml` | Configured | Python 3.12, ruff, pytest (uses tabs) |
| telemetry-simulator | `telemetry-simulator-ci.yml` | Configured | Python 3.12, ruff, pytest (uses tabs) |

---

## Per-Service Summary

| Service | Port | App | Health | Config | Schemas | Consumer | Publisher | Dockerfile | Tests | CI |
|---------|------|-----|--------|--------|---------|----------|-----------|------------|-------|----|
| telemetry-simulator | 8005 | ✅ | ✅ | ✅ | ❌ Empty | — N/A (source) | — N/A (HTTP) | ❌ Empty | ✅ 29 tests | ✅ |
| ingestion | 8001 | ✅ | ✅ | ✅ | ✅ | ❌ Empty | ✅ | ❌ Empty | ✅ 31 tests | ❌ Empty |
| ml-inference | 8002 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ Empty | ✅ 31 tests | ✅ |
| alerting | 8003 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ Empty | ✅ 31 tests | ✅ |
| notification | 8004 | ✅ | ✅ | ✅ | ✅ | ✅ | — N/A (sink) | ❌ Empty | ✅ 22 tests | ✅ |
| fleet-api | 8090 | ✅ | ✅ | ✅ | ✅ | ❌ Empty | ❌ Empty | ✅ | ✅ 68 tests | ✅ |

**Total: 212 tests passing** (29 + 31 + 31 + 31 + 22 + 68)

---

## Test Coverage by Service

| Service | Test Files | Tests | Key Coverage |
|---------|-----------|-------|--------------|
| telemetry-simulator | 2 | 29 | profiles generation (clamp, weather, anomaly types, vehicle types) |
| ingestion | 3 | 31 | schemas (Environment, Sensors, TelemetryEvent), `POST /ingest` validation |
| ml-inference | 4 | 31 | schemas, feature extraction (16 keys, road encoding), model loader (load, predict, determinism) |
| alerting | 5 | 31 | schemas, `create_alert` (201/200/409/500), consumer (create/update/duplicate/threshold), publisher (severity) |
| notification | 3 | 22 | schemas, email template rendering (7 fields) |
| fleet-api | 12 | 68 | Integration tests: CRUD controllers, repositories, hypertables, security roles |

---

## RabbitMQ Wiring Status

| Service | Consumer | Publisher | Exchange |
|---------|----------|-----------|----------|
| telemetry-simulator | — | HTTP POST to ingestion | — |
| ingestion | ❌ Empty | ✅ `aio_pika` | `telemetry.created` |
| ml-inference | ✅ `aio_pika` | ✅ `aio_pika` | `telemetry.created` → `anomaly-score.created` |
| alerting | ✅ `aio_pika` | ✅ `aio_pika` | `anomaly-score.created` → `alert-event.created` |
| notification | ✅ `aio_pika` | — | `alert-event.created` |
| fleet-api | ❌ Empty | ❌ Empty | — |

---

## Notable Changes Since 2026-07-27

### Bug Fixes
- **AlertResponse bug** — Added `AlertCreateResult` model to alerting schemas; `alert_client.py` now returns `created=True` on HTTP 201 and `created=False` on HTTP 200 (previously parsed raw dict, couldn't distinguish created vs existing).
- **Copy-paste title bug** — Fixed in alerting, ml-inference, and telemetry-simulator `main.py`. Still present in notification (`title="Ingestion Service"`).
- **PydanticProtectedNamespace warning** — Fixed in ml-inference `config.py` with `model_config = {"protected_namespaces": ("settings_",)}`.
- **pytest-asyncio warnings** — Resolved by adding `asyncio_default_fixture_loop_scope = function` to all 5 Python service `pytest.ini` files.

### Test Suites Added
- **144 Python tests** written across 5 services (17 test files + 4 conftest.py + 5 pytest.ini).
- **alerting**: 31 tests — schemas, alert_client, consumer, publisher, health.
- **ingestion**: 31 tests — schemas, `POST /ingest` endpoint, health.
- **ml-inference**: 31 tests — schemas, feature extraction, model loader, health.
- **notification**: 22 tests — schemas, email template, health.
- **telemetry-simulator**: 29 tests — profiles generation, health.

### Dependencies Cleaned Up
- All 5 services: `pika` removed, `aio-pika ==9.4.0` added where needed.
- All 5 services: `pytest` and `pytest-asyncio` added to `requirements.txt`.
- alerting/notification: added `httpx`, `tenacity` for HTTP clients.
- notification: added `aiosmtplib`, `jinja2` for email sending.
- telemetry-simulator: removed unused `requests` dependency.

---

## Cross-Cutting Issues

1. **`/readyz` is a stub** — All services return `{"status": "ready"}` unconditionally; RabbitMQ/DB connectivity checks not implemented.
2. **Dockerfiles are empty** — All 5 Python services have empty `Dockerfile` stubs.
3. **`ingestion-ci.yml` is empty** — The only CI file without content (0 bytes).
4. **CI indentation inconsistency** — Some workflows use spaces, others use tabs.
5. **`.gitignore` has markdown code-fence backticks** — First/last lines are `` ``` ``.
6. **No `pyproject.toml` or `ruff.toml`** — ruff uses defaults with no config file.
7. **Keycloak realm export missing** — `keycloak/realm-export.json/` is an empty directory.

---

## Next Steps (Recommended Order)

1. **Populate Dockerfiles** — container build instructions for all 5 Python services
2. **Implement `/readyz`** — wire RabbitMQ/DB connectivity checks
3. **Fix `ingestion-ci.yml`** — add CI workflow content
4. **Keycloak realm export** — create `realm-export.json` with `fleet-api` confidential client (needed for `SCOPE_service` and admin client to work)
5. **Write fleet-api integration tests** — requires PostgreSQL/TimescaleDB via Testcontainers (already partially done: 68 tests exist)
6. **Fix notification title bug** — `main.py` still uses `title="Ingestion Service"`
