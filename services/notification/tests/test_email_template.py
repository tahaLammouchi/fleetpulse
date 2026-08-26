from datetime import datetime, timezone
from uuid import UUID

from app.email_sender import render_alert_email
from app.schemas import AlertEvent, ManagerContact, VehicleDetail

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")


def _make_alert(severity: str = "warning", score: float = 0.7) -> AlertEvent:
    return AlertEvent(
        alert_id=VALID_UUID,
        vehicle_id=VALID_UUID,
        severity=severity,
        anomaly_score=score,
        triggered_at=datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc),
    )


def _make_vehicle() -> VehicleDetail:
    return VehicleDetail(
        id=VALID_UUID,
        licensePlate="AB-123-CD",
        fleetId=VALID_UUID,
        fleetName="Fleet A",
    )


def _make_manager() -> ManagerContact:
    return ManagerContact(
        id=VALID_UUID,
        email="manager@example.com",
        fullName="John Doe",
    )


def test_render_contains_manager_name():
    html = render_alert_email(_make_alert(), _make_vehicle(), _make_manager())
    assert "John Doe" in html


def test_render_contains_license_plate():
    html = render_alert_email(_make_alert(), _make_vehicle(), _make_manager())
    assert "AB-123-CD" in html


def test_render_contains_fleet_name():
    html = render_alert_email(_make_alert(), _make_vehicle(), _make_manager())
    assert "Fleet A" in html


def test_render_contains_anomaly_score():
    html = render_alert_email(
        _make_alert(score=0.85), _make_vehicle(), _make_manager()
    )
    assert "0.85" in html


def test_render_contains_severity_warning():
    html = render_alert_email(
        _make_alert(severity="warning"), _make_vehicle(), _make_manager()
    )
    assert "Alert" in html


def test_render_contains_severity_critical():
    html = render_alert_email(
        _make_alert(severity="critical"), _make_vehicle(), _make_manager()
    )
    assert "Critical" in html


def test_render_contains_dashboard_url():
    html = render_alert_email(_make_alert(), _make_vehicle(), _make_manager())
    assert "/alerts" in html
