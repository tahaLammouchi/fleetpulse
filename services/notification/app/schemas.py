# app/schemas.py
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import Literal, Optional


class AlertEvent(BaseModel):
    """Miroir de contracts/alert-event.schema.json."""
    alert_id: UUID
    vehicle_id: UUID
    severity: Literal["warning", "critical"]
    anomaly_score: float = Field(ge=0, le=1)
    triggered_at: datetime

    class Config:
        extra = "forbid"


class VehicleDetail(BaseModel):
    id: UUID
    licensePlate: str
    fleetId: UUID
    fleetName: str


class ManagerContact(BaseModel):
    id: UUID
    email: str
    fullName: str


class CreateNotificationHistoryRequest(BaseModel):
    """Body envoyé à POST /api/notifications-history."""
    alertId: UUID
    sentTo: str
    channel: Literal["EMAIL", "WEBHOOK"]
    status: Literal["SENT", "FAILED"]


class NotificationHistoryResponse(BaseModel):
    id: UUID
    alertId: UUID
    sentTo: str
    channel: str
    status: str
    sentAt: datetime