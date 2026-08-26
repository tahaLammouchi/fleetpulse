from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.schemas import Environment, Sensors, TelemetryEvent

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 7, 13, 10, 32, 0, tzinfo=timezone.utc)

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


class TestEnvironment:
    def test_valid(self):
        e = Environment(**VALID_ENV)
        assert e.humidity == 55.0

    def test_humidity_boundary_0(self):
        e = Environment(**{**VALID_ENV, "humidity": 0})
        assert e.humidity == 0

    def test_humidity_boundary_100(self):
        e = Environment(**{**VALID_ENV, "humidity": 100})
        assert e.humidity == 100

    def test_humidity_too_high(self):
        with pytest.raises(ValidationError):
            Environment(**{**VALID_ENV, "humidity": 101})

    def test_humidity_negative(self):
        with pytest.raises(ValidationError):
            Environment(**{**VALID_ENV, "humidity": -1})

    def test_wind_speed_negative(self):
        with pytest.raises(ValidationError):
            Environment(**{**VALID_ENV, "wind_speed": -1})

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            Environment(**VALID_ENV, extra_field="bad")


class TestSensors:
    def test_valid(self):
        s = Sensors(**VALID_SENSORS)
        assert s.oil_level == 74.0

    def test_oil_level_boundary(self):
        Sensors(**{**VALID_SENSORS, "oil_level": 0})
        Sensors(**{**VALID_SENSORS, "oil_level": 100})

    def test_oil_level_too_high(self):
        with pytest.raises(ValidationError):
            Sensors(**{**VALID_SENSORS, "oil_level": 101})

    def test_vibration_negative(self):
        with pytest.raises(ValidationError):
            Sensors(**{**VALID_SENSORS, "vibration": -1})

    def test_speed_negative(self):
        with pytest.raises(ValidationError):
            Sensors(**{**VALID_SENSORS, "speed": -1})

    def test_rpm_negative(self):
        with pytest.raises(ValidationError):
            Sensors(**{**VALID_SENSORS, "rpm": -1})

    def test_fuel_level_boundary(self):
        Sensors(**{**VALID_SENSORS, "fuel_level": 0})
        Sensors(**{**VALID_SENSORS, "fuel_level": 100})

    def test_fuel_level_too_high(self):
        with pytest.raises(ValidationError):
            Sensors(**{**VALID_SENSORS, "fuel_level": 101})

    def test_brake_wear_boundary(self):
        Sensors(**{**VALID_SENSORS, "brake_wear": 0})
        Sensors(**{**VALID_SENSORS, "brake_wear": 100})

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            Sensors(**VALID_SENSORS, extra_field="bad")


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

    def test_missing_vehicle_id(self):
        with pytest.raises(ValidationError):
            TelemetryEvent(
                timestamp=VALID_TS,
                mileage=100,
                environment=VALID_ENV,
                sensors=VALID_SENSORS,
            )
