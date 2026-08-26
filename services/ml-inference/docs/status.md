# ML-Inference Service — Project Status

> Last updated: 2026-08-26

## Overview

The ML-Inference Service computes anomaly scores from telemetry data received from the Ingestion Service. It is the third stage in the FleetPulse pipeline (port 8002).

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
| aio-pika | ==9.4.0 | Wired (consumer + publisher) |
| pydantic-settings | ==2.3.0 | Active |
| jsonschema | ==4.22.0 | Active |
| scikit-learn | ==1.5.0 | Active (IsolationForest model) |
| pandas | ==2.2.0 | Active (feature processing) |
| numpy | ==1.26.0 | Active |
| joblib | ==1.4.0 | Active (model bundle loading) |
| pytest | ==8.2.0 | Active (31 tests, all green) |
| pytest-asyncio | (unpinned) | Active |
| httpx | ==0.27.0 | Active (test client) |

---

## Application Structure

| File | Status | Notes |
|------|--------|-------|
| `app/main.py` | ✅ Present | FastAPI app with lifespan (consumer start), includes health router, `GET /` root endpoint |
| `app/health.py` | ✅ Present | `/healthz` and `/readyz` endpoints |
| `app/config.py` | ✅ Present | Pydantic Settings with RabbitMQ defaults, `protected_namespaces=("settings_",)` fix applied |
| `app/schemas.py` | ✅ Present | `EnvironmentData`, `SensorsData`, `TelemetryEvent`, `AnomalyScoreEvent` Pydantic models |
| `app/messaging/consumer.py` | ✅ Present | Consumes telemetry, runs model inference, publishes anomaly score |
| `app/messaging/publisher.py` | ✅ Present | Publishes `AnomalyScoreEvent` messages to RabbitMQ exchange |
| `app/feature_extraction.py` | ✅ Present | Extracts flat feature dict from `TelemetryEvent` for ML model (16 keys, road condition encoding) |
| `models/model_loader.py` | ✅ Present | `ModelBundle` class: loads IsolationForest + scaler + column list + score params from `.joblib` file |
| `app/__init__.py` | ✅ Present | Package marker |
| `Dockerfile` | ❌ Empty | No container build instructions |
| `requirements.txt` | ✅ Present | 12 dependencies including ML stack |
| `pytest.ini` | ✅ Present | `asyncio_mode=strict`, `asyncio_default_fixture_loop_scope=function` |
| `tests/conftest.py` | ✅ Present | Lifespan mocking (`start_consumer`, `fetch_vehicles`, `get_model_bundle`) |
| `.env.example` | ✅ Present | Template for env vars |
| `README.md` | ✅ Present | Basic run/test instructions |

---

## Tests

31 tests passing across 4 test files.

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `tests/test_health.py` | 3 | `/healthz`, `/readyz`, `/` root endpoint |
| `tests/test_schemas.py` | 9 | All Pydantic models: `EnvironmentData`, `SensorsData`, `TelemetryEvent`, `AnomalyScoreEvent` (validation, boundaries, extra fields) |
| `tests/test_feature_extraction.py` | 6 | `extract_features()`: returns 16 keys, maps sensors/environment, rain encoding, road condition encoding, unknown road condition fallback |
| `tests/test_model_loader.py` | 7 | `ModelBundle`: loads from joblib, feature columns non-empty, score params valid, `predict_score` returns float in range, deterministic, missing features handled |

---

## What's Done

- FastAPI application boots with lifespan (starts consumer on startup), serves `/healthz`, `/readyz`, and `/` endpoints
- Pydantic Settings model reads from `.env` (RabbitMQ host/port, service name)
- **RabbitMQ consumer** — consumes `TelemetryEvent` from `telemetry.created`, runs feature extraction + model inference, publishes anomaly score
- **RabbitMQ publisher** — publishes `AnomalyScoreEvent` to `anomaly-score.created` exchange
- **Feature extraction** — `extract_features()` converts `TelemetryEvent` to flat 16-key feature dict (sensors + environment + encoded categorical)
- **ML model loading** — `ModelBundle` loads IsolationForest + scaler + feature columns + score params from `.joblib`
- **Pydantic models** — `EnvironmentData`, `SensorsData`, `TelemetryEvent`, `AnomalyScoreEvent` with strict validation
- **PydanticProtectedNamespace fix** — `config.py` uses `model_config = {"protected_namespaces": ("settings_",)}` to avoid `model_` field name conflicts
- **Test suite** — 31 tests passing (schemas, feature_extraction, model_loader, health)
- **pytest.ini** configured with `asyncio_mode=strict` and `asyncio_default_fixture_loop_scope=function`
- CI workflow configured (`ml-inference-ci.yml`) with ruff linting and pytest

## What's Not Done

- **Dockerfile** — empty, no container build steps
- **`/readyz`** — returns `{"status": "ready"}` unconditionally; RabbitMQ check not implemented
- **No production model file** — `.joblib` model bundle must be trained and placed in `models/` directory

---

## Known Issues

1. **Copy-paste title bug** — `main.py` uses `title="Ingestion Service"` instead of `title="ML-Inference Service"`.
2. **`/readyz` is a stub** — has a TODO comment (`# à compléter : vérifier connexion RabbitMQ`) but no actual check.
3. **Dockerfile is empty** — no container build instructions.
4. **No production model file** — the `ModelBundle` loader expects a `.joblib` file that must be trained separately.
