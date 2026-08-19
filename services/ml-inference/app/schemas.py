# app/schemas.py
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import Optional


class EnvironmentData(BaseModel):
    """Miroir de la propriété 'environment' de telemetry.schema.json."""
    temperature: float
    humidity: float = Field(ge=0, le=100)
    pressure: float
    rain: bool
    wind_speed: float = Field(ge=0)
    road_condition: str

    class Config:
        extra = "forbid"


class SensorsData(BaseModel):
    """Miroir de la propriété 'sensors' de telemetry.schema.json."""
    engine_temperature: float
    oil_level: float = Field(ge=0, le=100)
    oil_pressure: float = Field(ge=0)
    vibration: float = Field(ge=0)
    speed: float = Field(ge=0)
    rpm: float = Field(ge=0)
    fuel_level: float = Field(ge=0, le=100)
    fuel_consumption: float = Field(ge=0)
    battery_voltage: float = Field(ge=0)
    brake_wear: float = Field(ge=0, le=100)

    class Config:
        extra = "forbid"


class TelemetryEvent(BaseModel):
    """Strictement conforme à contracts/telemetry.schema.json (structure imbriquée)."""
    vehicle_id: UUID
    timestamp: datetime
    mileage: float = Field(ge=0)
    environment: EnvironmentData
    sensors: SensorsData
    anomaly_type: Optional[str] = None  # présent uniquement sur les lectures anormales du simulateur

    class Config:
        extra = "forbid"


class AnomalyScoreEvent(BaseModel):
    """Strictement conforme à contracts/anomaly-score.schema.json."""
    vehicle_id: UUID
    timestamp: datetime
    score: float = Field(ge=0, le=1)
    model_version: str

    class Config:
        extra = "forbid"