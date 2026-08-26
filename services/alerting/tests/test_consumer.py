import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest

from app.alert_client import DuplicateAlertError
from app.messaging.consumer import on_anomaly_score_message
from app.schemas import AlertCreateResult, AlertResponse

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc)

SCORE_PAYLOAD = {
    "vehicle_id": str(VALID_UUID),
    "timestamp": "2026-01-15T10:30:00Z",
    "score": 0.85,
    "model_version": "v1",
}

ALERT_RESPONSE_JSON = {
    "id": str(VALID_UUID),
    "vehicleId": str(VALID_UUID),
    "anomalyScoreValue": 0.85,
    "modelVersion": "v1",
    "status": "OPEN",
    "triggeredAt": "2026-01-15T10:30:00Z",
}


def _make_message(payload: dict) -> MagicMock:
    body = json.dumps(payload).encode()
    msg = MagicMock()
    msg.body = body
    msg.process.return_value.__enter__ = MagicMock(return_value=None)
    msg.process.return_value.__exit__ = MagicMock(return_value=False)
    return msg


@pytest.mark.asyncio
@patch("app.messaging.consumer.publish_alert_created", new_callable=AsyncMock)
@patch("app.messaging.consumer.get_threshold", new_callable=AsyncMock, return_value=0.5)
@patch("app.messaging.consumer.get_vehicle_type", new_callable=AsyncMock, return_value="VAN")
@patch("app.messaging.consumer.create_alert", new_callable=AsyncMock)
async def test_create_alert_publishes_notification(
    mock_create_alert,
    mock_get_vehicle_type,
    mock_get_threshold,
    mock_publish,
):
    alert = AlertResponse(**ALERT_RESPONSE_JSON)
    mock_create_alert.return_value = AlertCreateResult(created=True, alert=alert)

    msg = _make_message(SCORE_PAYLOAD)
    await on_anomaly_score_message(msg)

    mock_create_alert.assert_called_once()
    mock_publish.assert_called_once()


@pytest.mark.asyncio
@patch("app.messaging.consumer.publish_alert_created", new_callable=AsyncMock)
@patch("app.messaging.consumer.get_threshold", new_callable=AsyncMock, return_value=0.5)
@patch("app.messaging.consumer.get_vehicle_type", new_callable=AsyncMock, return_value="VAN")
@patch("app.messaging.consumer.create_alert", new_callable=AsyncMock)
async def test_update_alert_does_not_publish(
    mock_create_alert,
    mock_get_vehicle_type,
    mock_get_threshold,
    mock_publish,
):
    alert = AlertResponse(**ALERT_RESPONSE_JSON)
    mock_create_alert.return_value = AlertCreateResult(created=False, alert=alert)

    msg = _make_message(SCORE_PAYLOAD)
    await on_anomaly_score_message(msg)

    mock_create_alert.assert_called_once()
    mock_publish.assert_not_called()


@pytest.mark.asyncio
@patch("app.messaging.consumer.publish_alert_created", new_callable=AsyncMock)
@patch("app.messaging.consumer.get_threshold", new_callable=AsyncMock, return_value=0.5)
@patch("app.messaging.consumer.get_vehicle_type", new_callable=AsyncMock, return_value="VAN")
@patch("app.messaging.consumer.create_alert", new_callable=AsyncMock)
async def test_duplicate_alert_does_not_publish(
    mock_create_alert,
    mock_get_vehicle_type,
    mock_get_threshold,
    mock_publish,
):
    mock_create_alert.side_effect = DuplicateAlertError("duplicate")

    msg = _make_message(SCORE_PAYLOAD)
    await on_anomaly_score_message(msg)

    mock_create_alert.assert_called_once()
    mock_publish.assert_not_called()


@pytest.mark.asyncio
@patch("app.messaging.consumer.get_threshold", new_callable=AsyncMock, return_value=0.5)
@patch("app.messaging.consumer.get_vehicle_type", new_callable=AsyncMock, return_value="VAN")
@patch("app.messaging.consumer.create_alert", new_callable=AsyncMock)
async def test_score_below_threshold_no_alert(
    mock_create_alert,
    mock_get_vehicle_type,
    mock_get_threshold,
):
    low_score_payload = {**SCORE_PAYLOAD, "score": 0.3}
    msg = _make_message(low_score_payload)
    await on_anomaly_score_message(msg)

    mock_create_alert.assert_not_called()
