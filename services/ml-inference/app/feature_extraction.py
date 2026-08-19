# app/feature_extraction.py
from app.schemas import TelemetryEvent

# IMPORTANT : ce mapping doit rester STRICTEMENT identique à celui
# utilisé dans training/train_model.py (prepare_features), sinon le
# modèle reçoit des features encodées différemment de l'entraînement.
ROAD_CONDITION_MAP = {
    "NORMAL": 0, "DRY": 1, "WET": 2, "DANGEROUS": 3
}


def extract_features(event: TelemetryEvent) -> dict:
    """
    Construit le dict de features à plat, dans le format attendu
    par ModelBundle.predict_score() (mêmes clés que feature_columns
    sauvegardé à l'entraînement).
    """
    return {
        "engine_temperature": event.sensors.engine_temperature,
        "oil_level": event.sensors.oil_level,
        "oil_pressure": event.sensors.oil_pressure,
        "vibration": event.sensors.vibration,
        "speed": event.sensors.speed,
        "rpm": event.sensors.rpm,
        "fuel_level": event.sensors.fuel_level,
        "fuel_consumption": event.sensors.fuel_consumption,
        "battery_voltage": event.sensors.battery_voltage,
        "brake_wear": event.sensors.brake_wear,
        "ambient_temperature": event.environment.temperature,
        "wind_speed": event.environment.wind_speed,
        "road_condition_encoded": ROAD_CONDITION_MAP.get(event.environment.road_condition, 0),
        "rain_encoded": int(event.environment.rain),
        "humidity": event.environment.humidity,
        "atmospheric_pressure": event.environment.pressure,
    }