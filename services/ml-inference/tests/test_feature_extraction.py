from datetime import datetime, timezone
from uuid import UUID

from app.feature_extraction import ROAD_CONDITION_MAP, extract_features
from app.schemas import TelemetryEvent

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc)


def _make_event(
    environment: dict | None = None,
    sensors: dict | None = None,
    **overrides,
) -> TelemetryEvent:
    env = environment or {
        "temperature": 22.5,
        "humidity": 55.0,
        "pressure": 1013.2,
        "rain": False,
        "wind_speed": 10.5,
        "road_condition": "NORMAL",
    }
    sens = sensors or {
        "engine_temperature": 87.2,
        "oil_level": 74.0,
        "oil_pressure": 3.5,
        "vibration": 2.1,
        "speed": 65.0,
        "rpm": 1820,
        "fuel_level": 70.0,
        "fuel_consumption": 8.5,
        "battery_voltage": 13.8,
        "brake_wear": 35.0,
    }
    return TelemetryEvent(
        vehicle_id=VALID_UUID,
        timestamp=VALID_TS,
        mileage=45230.5,
        environment=env,
        sensors=sens,
        **overrides,
    )


def test_extract_features_returns_16_keys():
    event = _make_event()
    features = extract_features(event)
    assert len(features) == 16


def test_extract_features_maps_sensors():
    event = _make_event()
    features = extract_features(event)
    assert features["engine_temperature"] == 87.2
    assert features["oil_level"] == 74.0
    assert features["oil_pressure"] == 3.5
    assert features["vibration"] == 2.1
    assert features["speed"] == 65.0
    assert features["rpm"] == 1820
    assert features["fuel_level"] == 70.0
    assert features["fuel_consumption"] == 8.5
    assert features["battery_voltage"] == 13.8
    assert features["brake_wear"] == 35.0


def test_extract_features_maps_environment():
    event = _make_event()
    features = extract_features(event)
    assert features["ambient_temperature"] == 22.5
    assert features["wind_speed"] == 10.5
    assert features["humidity"] == 55.0
    assert features["atmospheric_pressure"] == 1013.2
    assert features["rain_encoded"] == 0


def test_extract_features_rain_encoded():
    env = {
        "temperature": 18.0,
        "humidity": 80.0,
        "pressure": 1005.0,
        "rain": True,
        "wind_speed": 20.0,
        "road_condition": "WET",
    }
    event = _make_event(environment=env)
    features = extract_features(event)
    assert features["rain_encoded"] == 1


def test_extract_features_road_condition_encoding():
    for condition, expected in ROAD_CONDITION_MAP.items():
        env = {
            "temperature": 20.0,
            "humidity": 50.0,
            "pressure": 1013.0,
            "rain": False,
            "wind_speed": 10.0,
            "road_condition": condition,
        }
        event = _make_event(environment=env)
        features = extract_features(event)
        assert features["road_condition_encoded"] == expected


def test_extract_features_unknown_road_condition_defaults_to_0():
    env = {
        "temperature": 20.0,
        "humidity": 50.0,
        "pressure": 1013.0,
        "rain": False,
        "wind_speed": 10.0,
        "road_condition": "UNKNOWN_CONDITION",
    }
    event = _make_event(environment=env)
    features = extract_features(event)
    assert features["road_condition_encoded"] == 0
