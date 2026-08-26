from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.schemas import AnomalyScoreEvent, EnvironmentData, SensorsData, TelemetryEvent

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc)

VALID_ENV = {
    "temperature": 22.5,
    "humidity": 55.0,
    "pressure": 1013.2,
    "rain": False,
    "wind_speed": 10.5,
    "road_condition": "NORMAL",
}

VALID_SENSORS = {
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


class TestEnvironmentData:
    def test_valid(self):
        e = EnvironmentData(**VALID_ENV)
        assert e.humidity == 55.0

    def test_humidity_out_of_range(self):
        with pytest.raises(ValidationError):
            EnvironmentData(**{**VALID_ENV, "humidity": 150})

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            EnvironmentData(**VALID_ENV, extra_field="bad")


class TestSensorsData:
    def test_valid(self):
        s = SensorsData(**VALID_SENSORS)
        assert s.oil_level == 74.0

    def test_oil_level_out_of_range(self):
        with pytest.raises(ValidationError):
            SensorsData(**{**VALID_SENSORS, "oil_level": 120})

    def test_vibration_negative(self):
        with pytest.raises(ValidationError):
            SensorsData(**{**VALID_SENSORS, "vibration": -1})

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            SensorsData(**VALID_SENSORS, extra_field="bad")


class TestTelemetryEvent:
    def test_valid(self):
        e = TelemetryEvent(
            vehicle_id=VALID_UUID,
            timestamp=VALID_TS,
            mileage=45230.5,
            environment=VALID_ENV,
            sensors=VALID_SENSORS,
        )
        assert e.mileage == 45230.5

    def test_mileage_negative(self):
        with pytest.raises(ValidationError):
            TelemetryEvent(
                vehicle_id=VALID_UUID,
                timestamp=VALID_TS,
                mileage=-1,
                environment=VALID_ENV,
                sensors=VALID_SENSORS,
            )

    def test_optional_anomaly_type(self):
        e = TelemetryEvent(
            vehicle_id=VALID_UUID,
            timestamp=VALID_TS,
            mileage=100,
            environment=VALID_ENV,
            sensors=VALID_SENSORS,
            anomaly_type="overheating",
        )
        assert e.anomaly_type == "overheating"

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            TelemetryEvent(
                vehicle_id=VALID_UUID,
                timestamp=VALID_TS,
                mileage=100,
                environment=VALID_ENV,
                sensors=VALID_SENSORS,
                extra_field="bad",
            )


class TestAnomalyScoreEvent:
    def test_valid(self):
        e = AnomalyScoreEvent(
            vehicle_id=VALID_UUID,
            timestamp=VALID_TS,
            score=0.75,
            model_version="v1",
        )
        assert e.score == 0.75

    def test_score_too_high(self):
        with pytest.raises(ValidationError):
            AnomalyScoreEvent(
                vehicle_id=VALID_UUID,
                timestamp=VALID_TS,
                score=1.5,
                model_version="v1",
            )

    def test_score_negative(self):
        with pytest.raises(ValidationError):
            AnomalyScoreEvent(
                vehicle_id=VALID_UUID,
                timestamp=VALID_TS,
                score=-0.1,
                model_version="v1",
            )

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            AnomalyScoreEvent(
                vehicle_id=VALID_UUID,
                timestamp=VALID_TS,
                score=0.5,
                model_version="v1",
                extra="bad",
            )
