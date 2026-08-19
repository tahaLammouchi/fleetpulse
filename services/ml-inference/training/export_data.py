# training/export_data.py
import os

import pandas as pd
from sqlalchemy import create_engine

DATABASE_HOST = os.getenv("DATABASE_HOST", "localhost")
DATABASE_PORT = os.getenv("DATABASE_PORT", "5432")
DATABASE_NAME = os.getenv("DATABASE_NAME", "fleetpulse")
DATABASE_USERNAME = os.getenv("DATABASE_USERNAME", "fleetpulse")
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD", "fleetpulse")

DB_URL = (
    f"postgresql://{DATABASE_USERNAME}:{DATABASE_PASSWORD}"
    f"@{DATABASE_HOST}:{DATABASE_PORT}/{DATABASE_NAME}"
)

def export_telemetry_with_vehicle_type() -> pd.DataFrame:
    engine = create_engine(DB_URL)
    query = """
        SELECT 
            tr.time,
            tr.vehicle_id,
            v.vehicle_type,
            tr.mileage,
            tr.ambient_temperature,
            tr.humidity,
            tr.atmospheric_pressure,
            tr.rain,
            tr.wind_speed,
            tr.road_condition,
            tr.engine_temperature,
            tr.oil_level,
            tr.oil_pressure,
            tr.vibration,
            tr.speed,
            tr.rpm,
            tr.fuel_level,
            tr.fuel_consumption,
            tr.battery_voltage,
            tr.brake_wear
        FROM telemetry_readings tr
        JOIN vehicle v ON v.id = tr.vehicle_id
        ORDER BY tr.time
    """
    df = pd.read_sql(query, engine)
    print(f"Exporté : {len(df)} lignes, {df['vehicle_id'].nunique()} véhicules")
    return df

if __name__ == "__main__":
    df = export_telemetry_with_vehicle_type()
    df.to_parquet("training/telemetry_export.parquet", index=False)
    print("Sauvegardé dans training/telemetry_export.parquet")