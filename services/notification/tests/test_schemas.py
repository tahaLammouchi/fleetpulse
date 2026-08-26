from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.schemas import (
    AlertEvent,
    CreateNotificationHistoryRequest,
    ManagerContact,
    NotificationHistoryResponse,
    VehicleDetail,
)

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc)


class TestAlertEvent:
    def test_valid_warning(self):
        e = AlertEvent(
            alert_id=VALID_UUID,
            vehicle_id=VALID_UUID,
            severity="warning",
            anomaly_score=0.7,
            triggered_at=VALID_TS,
        )
        assert e.severity == "warning"

    def test_valid_critical(self):
        e = AlertEvent(
            alert_id=VALID_UUID,
            vehicle_id=VALID_UUID,
            severity="critical",
            anomaly_score=0.95,
            triggered_at=VALID_TS,
        )
        assert e.severity == "critical"

    def test_invalid_severity(self):
        with pytest.raises(ValidationError):
            AlertEvent(
                alert_id=VALID_UUID,
                vehicle_id=VALID_UUID,
                severity="high",
                anomaly_score=0.9,
                triggered_at=VALID_TS,
            )

    def test_score_out_of_range(self):
        with pytest.raises(ValidationError):
            AlertEvent(
                alert_id=VALID_UUID,
                vehicle_id=VALID_UUID,
                severity="warning",
                anomaly_score=1.5,
                triggered_at=VALID_TS,
            )

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError):
            AlertEvent(
                alert_id=VALID_UUID,
                vehicle_id=VALID_UUID,
                severity="warning",
                anomaly_score=0.5,
                triggered_at=VALID_TS,
                extra="bad",
            )


class TestVehicleDetail:
    def test_valid(self):
        v = VehicleDetail(
            id=VALID_UUID,
            licensePlate="AB-123-CD",
            fleetId=VALID_UUID,
            fleetName="Fleet A",
        )
        assert v.licensePlate == "AB-123-CD"


class TestManagerContact:
    def test_valid(self):
        m = ManagerContact(
            id=VALID_UUID,
            email="manager@example.com",
            fullName="John Doe",
        )
        assert m.email == "manager@example.com"


class TestCreateNotificationHistoryRequest:
    def test_valid_sent(self):
        r = CreateNotificationHistoryRequest(
            alertId=VALID_UUID,
            sentTo="manager@example.com",
            channel="EMAIL",
            status="SENT",
        )
        assert r.status == "SENT"

    def test_valid_failed(self):
        r = CreateNotificationHistoryRequest(
            alertId=VALID_UUID,
            sentTo="manager@example.com",
            channel="EMAIL",
            status="FAILED",
        )
        assert r.status == "FAILED"

    def test_invalid_channel(self):
        with pytest.raises(ValidationError):
            CreateNotificationHistoryRequest(
                alertId=VALID_UUID,
                sentTo="manager@example.com",
                channel="SMS",
                status="SENT",
            )

    def test_invalid_status(self):
        with pytest.raises(ValidationError):
            CreateNotificationHistoryRequest(
                alertId=VALID_UUID,
                sentTo="manager@example.com",
                channel="EMAIL",
                status="PENDING",
            )


class TestNotificationHistoryResponse:
    def test_valid(self):
        r = NotificationHistoryResponse(
            id=VALID_UUID,
            alertId=VALID_UUID,
            sentTo="manager@example.com",
            channel="EMAIL",
            status="SENT",
            sentAt=VALID_TS,
        )
        assert r.channel == "EMAIL"
