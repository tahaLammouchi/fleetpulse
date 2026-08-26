import pytest

from app.profiles import (
    ANOMALY_TYPES,
    NORMAL_PROFILES,
    _infer_weather_type,
    clamp,
    generate_anomaly_reading,
    generate_environment,
    generate_normal_reading,
    get_weather_modifiers,
    initial_mileage_for,
)


class TestClamp:
    def test_within_range(self):
        assert clamp(5, 0, 10) == 5

    def test_below_minimum(self):
        assert clamp(-1, 0, 10) == 0

    def test_above_maximum(self):
        assert clamp(15, 0, 10) == 10

    def test_at_boundaries(self):
        assert clamp(0, 0, 10) == 0
        assert clamp(10, 0, 10) == 10


class TestGetWeatherModifiers:
    def test_normal(self):
        mods = get_weather_modifiers("NORMAL")
        assert mods["engine_temperature_add"] == 0
        assert mods["vibration_mult"] == 1.0

    def test_hot(self):
        mods = get_weather_modifiers("HOT")
        assert mods["engine_temperature_add"] == 8

    def test_cold(self):
        mods = get_weather_modifiers("COLD")
        assert mods["engine_temperature_add"] == -6

    def test_unknown_falls_back_to_normal(self):
        mods = get_weather_modifiers("UNKNOWN")
        assert mods == get_weather_modifiers("NORMAL")


class TestInferWeatherType:
    def test_storm(self):
        assert _infer_weather_type(20, 50, True) == "STORM"

    def test_rainy(self):
        assert _infer_weather_type(18, 10, True) == "RAINY"

    def test_hot(self):
        assert _infer_weather_type(35, 10, False) == "HOT"

    def test_cold(self):
        assert _infer_weather_type(5, 10, False) == "COLD"

    def test_normal(self):
        assert _infer_weather_type(22, 10, False) == "NORMAL"


class TestInitialMileageFor:
    def test_valid_types(self):
        for vtype in NORMAL_PROFILES:
            mileage = initial_mileage_for(vtype)
            assert isinstance(mileage, float)
            assert mileage >= 0

    def test_unknown_type_raises(self):
        with pytest.raises(ValueError, match="Unknown vehicle type"):
            initial_mileage_for("UNKNOWN")


class TestGenerateEnvironment:
    def test_initial(self):
        env = generate_environment()
        assert "temperature" in env
        assert "humidity" in env
        assert "pressure" in env
        assert "rain" in env
        assert "wind_speed" in env
        assert "road_condition" in env
        assert "weather_type" in env
        assert 0 <= env["humidity"] <= 100
        assert env["wind_speed"] >= 0

    def test_evolution(self):
        prev = generate_environment()
        evolved = generate_environment(previous=prev)
        assert "temperature" in evolved
        assert 0 <= evolved["humidity"] <= 100

    def test_road_condition_valid(self):
        env = generate_environment()
        assert env["road_condition"] in ("NORMAL", "DRY", "WET", "DANGEROUS")


class TestGenerateNormalReading:
    def test_valid_van(self):
        reading = generate_normal_reading("VAN", 100000, 300)
        assert "mileage" in reading
        assert "environment" in reading
        assert "sensors" in reading
        assert reading["mileage"] >= 100000

    def test_valid_truck(self):
        reading = generate_normal_reading("TRUCK", 200000, 300)
        assert reading["mileage"] >= 200000

    def test_valid_car(self):
        reading = generate_normal_reading("CAR", 50000, 300)
        assert reading["mileage"] >= 50000

    def test_unknown_type_raises(self):
        with pytest.raises(ValueError, match="Unknown vehicle type"):
            generate_normal_reading("UNKNOWN", 0, 0)

    def test_sensors_all_present(self):
        reading = generate_normal_reading("CAR", 50000, 300)
        expected_keys = {
            "engine_temperature", "oil_level", "oil_pressure", "vibration",
            "speed", "rpm", "fuel_level", "fuel_consumption",
            "battery_voltage", "brake_wear",
        }
        assert expected_keys == set(reading["sensors"].keys())

    def test_environment_all_present(self):
        reading = generate_normal_reading("CAR", 50000, 300)
        expected_keys = {
            "temperature", "humidity", "pressure", "rain",
            "wind_speed", "road_condition",
        }
        assert expected_keys == set(reading["environment"].keys())


class TestGenerateAnomalyReading:
    def test_returns_anomaly_type(self):
        reading = generate_anomaly_reading("CAR", 50000, 300)
        assert "anomaly_type" in reading
        assert reading["anomaly_type"] in ANOMALY_TYPES

    def test_valid_structure(self):
        reading = generate_anomaly_reading("VAN", 100000, 300)
        assert "mileage" in reading
        assert "sensors" in reading
        assert "environment" in reading

    def test_all_anomaly_types_producible(self):
        produced = set()
        for _ in range(200):
            reading = generate_anomaly_reading("TRUCK", 200000, 300)
            produced.add(reading["anomaly_type"])
        assert produced == set(ANOMALY_TYPES)
