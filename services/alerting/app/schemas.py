# app/schemas.py
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import Literal, Optional


class AnomalyScoreEvent(BaseModel):
    """Miroir de contracts/anomaly-score.schema.json."""
    vehicle_id: UUID
    timestamp: datetime
    score: float = Field(ge=0, le=1)
    model_version: str

    class Config:
        extra = "forbid"


class AlertThresholdResponse(BaseModel):
    """Miroir de la réponse GET /api/alert-thresholds."""
    id: UUID
    vehicleType: Optional[str] = None
    modelVersion: str
    thresholdValue: float
    updatedAt: datetime


class CreateAlertRequest(BaseModel):
    """Body envoyé à POST /api/alerts."""
    vehicleId: UUID
    anomalyScoreValue: float
    modelVersion: str
    triggeredAt: datetime


class AlertResponse(BaseModel):
    """Réponse reçue de POST /api/alerts."""
    id: UUID
    vehicleId: UUID
    anomalyScoreValue: float
    modelVersion: str
    status: str
    triggeredAt: datetime


class AlertCreateResult(BaseModel):
    """Résultat structuré de create_alert, distinguant création vs mise à jour."""
    created: bool
    alert: AlertResponse


class AlertEvent(BaseModel):
    """Miroir de contracts/alert-event.schema.json."""
    alert_id: UUID
    vehicle_id: UUID
    severity: Literal["warning", "critical"]
    anomaly_score: float = Field(ge=0, le=1)
    triggered_at: datetime

    class Config:
        extra = "forbid"