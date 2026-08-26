from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from uuid import UUID

import httpx
import pytest

from app.alert_client import DuplicateAlertError, create_alert
from app.schemas import CreateAlertRequest

VALID_UUID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
VALID_TS = datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc)

SAMPLE_ALERT_JSON = {
    "id": str(VALID_UUID),
    "vehicleId": str(VALID_UUID),
    "anomalyScoreValue": 0.8,
    "modelVersion": "v1",
    "status": "OPEN",
    "triggeredAt": "2026-01-15T10:30:00Z",
}


def _make_request() -> CreateAlertRequest:
    return CreateAlertRequest(
        vehicleId=VALID_UUID,
        anomalyScoreValue=0.8,
        modelVersion="v1",
        triggeredAt=VALID_TS,
    )


def _make_httpx_response(status_code: int, json_data: dict | None = None) -> httpx.Response:
    return httpx.Response(
        status_code=status_code,
        json=json_data or SAMPLE_ALERT_JSON,
        request=httpx.Request("POST", "http://fleet-api/api/alerts"),
    )


def _patch_httpx(response: httpx.Response):
    mock_transport = AsyncMock()
    mock_transport.handle_request.return_value = response
    return patch("app.alert_client.httpx.AsyncClient", return_value=AsyncMock(
        post=AsyncMock(return_value=response),
        __aenter__=AsyncMock(),
        __aexit__=AsyncMock(return_value=False),
    ))


@pytest.mark.asyncio
async def test_create_alert_returns_created_true_on_201():
    resp = _make_httpx_response(201)

    with (
        patch("app.alert_client.get_auth_headers", new_callable=AsyncMock, return_value={}),
        patch("app.alert_client.httpx.AsyncClient") as MockClient,
    ):
        mock_ctx = AsyncMock()
        mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
        mock_ctx.__aexit__ = AsyncMock(return_value=False)
        mock_ctx.post = AsyncMock(return_value=resp)
        MockClient.return_value = mock_ctx

        result = await create_alert(_make_request())

    assert result.created is True
    assert result.alert.id == VALID_UUID
    assert result.alert.anomalyScoreValue == 0.8


@pytest.mark.asyncio
async def test_create_alert_returns_created_false_on_200():
    resp = _make_httpx_response(200)

    with (
        patch("app.alert_client.get_auth_headers", new_callable=AsyncMock, return_value={}),
        patch("app.alert_client.httpx.AsyncClient") as MockClient,
    ):
        mock_ctx = AsyncMock()
        mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
        mock_ctx.__aexit__ = AsyncMock(return_value=False)
        mock_ctx.post = AsyncMock(return_value=resp)
        MockClient.return_value = mock_ctx

        result = await create_alert(_make_request())

    assert result.created is False
    assert result.alert.id == VALID_UUID


@pytest.mark.asyncio
async def test_create_alert_raises_on_409():
    resp = _make_httpx_response(409)

    with (
        patch("app.alert_client.get_auth_headers", new_callable=AsyncMock, return_value={}),
        patch("app.alert_client.httpx.AsyncClient") as MockClient,
    ):
        mock_ctx = AsyncMock()
        mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
        mock_ctx.__aexit__ = AsyncMock(return_value=False)
        mock_ctx.post = AsyncMock(return_value=resp)
        MockClient.return_value = mock_ctx

        with pytest.raises(DuplicateAlertError):
            await create_alert(_make_request())


@pytest.mark.asyncio
async def test_create_alert_raises_on_500():
    resp = _make_httpx_response(500)

    with (
        patch("app.alert_client.get_auth_headers", new_callable=AsyncMock, return_value={}),
        patch("app.alert_client.httpx.AsyncClient") as MockClient,
    ):
        mock_ctx = AsyncMock()
        mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
        mock_ctx.__aexit__ = AsyncMock(return_value=False)
        mock_ctx.post = AsyncMock(return_value=resp)
        MockClient.return_value = mock_ctx

        with pytest.raises(httpx.HTTPStatusError):
            await create_alert(_make_request())
