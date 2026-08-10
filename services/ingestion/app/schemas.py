from datetime import datetime
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


CONTRACTS_DIR = Path(__file__).resolve().parents[3] / "contracts"


class Environment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    temperature: float
    humidity: float = Field(ge=0, le=100)
    pressure: float
    rain: bool
    wind_speed: float = Field(ge=0)
    road_condition: str


class Sensors(BaseModel):
    model_config = ConfigDict(extra="forbid")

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


class TelemetryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_id: UUID
    timestamp: datetime
    mileage: float = Field(ge=0)

    environment: Environment
    sensors: Sensors

    anomaly_type: str | None = None
