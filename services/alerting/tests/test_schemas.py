from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.schemas import (
    AlertCreateResult,
    AlertEvent,
    AlertResponse,
    AlertThresholdResponse,
    AnomalyScoreEvent,
    CreateAlertRequest,
)

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc)


class TestAnomalyScoreEvent:
    def test_valid(self):
        e = AnomalyScoreEvent(
            vehicle_id=VALID_UUID,
            timestamp=VALID_TS,
            score=0.75,
            model_version="v1",
        )
        assert e.score == 0.75

    def test_score_boundaries(self):
        AnomalyScoreEvent(
            vehicle_id=VALID_UUID, timestamp=VALID_TS, score=0.0, model_version="v1"
        )
        AnomalyScoreEvent(
            vehicle_id=VALID_UUID, timestamp=VALID_TS, score=1.0, model_version="v1"
        )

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

    def test_missing_field(self):
        with pytest.raises(ValidationError):
            AnomalyScoreEvent(
                vehicle_id=VALID_UUID,
                timestamp=VALID_TS,
            )


class TestCreateAlertRequest:
    def test_valid(self):
        r = CreateAlertRequest(
            vehicleId=VALID_UUID,
            anomalyScoreValue=0.8,
            modelVersion="v1",
            triggeredAt=VALID_TS,
        )
        assert r.anomalyScoreValue == 0.8


class TestAlertResponse:
    def test_valid(self):
        r = AlertResponse(
            id=VALID_UUID,
            vehicleId=VALID_UUID,
            anomalyScoreValue=0.8,
            modelVersion="v1",
            status="OPEN",
            triggeredAt=VALID_TS,
        )
        assert r.status == "OPEN"


class TestAlertThresholdResponse:
    def test_valid(self):
        t = AlertThresholdResponse(
            id=VALID_UUID,
            vehicleType="VAN",
            modelVersion="v1",
            thresholdValue=0.6,
            updatedAt=VALID_TS,
        )
        assert t.thresholdValue == 0.6

    def test_vehicle_type_optional(self):
        t = AlertThresholdResponse(
            id=VALID_UUID,
            modelVersion="v1",
            thresholdValue=0.6,
            updatedAt=VALID_TS,
        )
        assert t.vehicleType is None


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


class TestAlertCreateResult:
    def test_created_true(self):
        alert = AlertResponse(
            id=VALID_UUID,
            vehicleId=VALID_UUID,
            anomalyScoreValue=0.8,
            modelVersion="v1",
            status="OPEN",
            triggeredAt=VALID_TS,
        )
        r = AlertCreateResult(created=True, alert=alert)
        assert r.created is True
        assert r.alert.id == VALID_UUID

    def test_created_false(self):
        alert = AlertResponse(
            id=VALID_UUID,
            vehicleId=VALID_UUID,
            anomalyScoreValue=0.9,
            modelVersion="v1",
            status="UPDATED",
            triggeredAt=VALID_TS,
        )
        r = AlertCreateResult(created=False, alert=alert)
        assert r.created is False
