from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

VALID_PAYLOAD = {
    "vehicle_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "timestamp": "2026-07-13T10:32:00Z",
    "mileage": 45230.5,

    "environment": {
        "temperature": 22.5,
        "humidity": 55.0,
        "pressure": 1013.2,
        "rain": False,
        "wind_speed": 10.5,
        "road_condition": "NORMAL",
    },

    "sensors": {
        "engine_temperature": 87.2,
        "oil_level": 74.0,
        "oil_pressure": 3.5,
        "vibration": 2.1,
        "speed": 65.0,
        "rpm": 1820,
        "fuel_level": 70.0,
        "fuel_consumption": 8.5,
        "battery_voltage": 13.8,
        "brake_wear": 35.0,
    },
}


@pytest.mark.asyncio
async def test_ingest_valid_payload():
    """
    Vérifie qu'une télémétrie valide est acceptée
    et publiée vers RabbitMQ.
    """

    with patch(
        "app.main.publish_telemetry",
        new_callable=AsyncMock,
    ) as mock_publish:

        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:

            response = await client.post(
                "/ingest",
                json=VALID_PAYLOAD,
            )

    assert response.status_code == 202
    mock_publish.assert_called_once()


@pytest.mark.asyncio
async def test_ingest_rejects_missing_field():
    """
    Vérifie qu'une télémétrie sans mileage est rejetée.
    """

    invalid_payload = {
        **VALID_PAYLOAD
    }

    del invalid_payload["mileage"]

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_rejects_missing_environment():
    """
    Vérifie qu'une télémétrie sans environment est rejetée.
    """

    invalid_payload = {
        **VALID_PAYLOAD
    }

    del invalid_payload["environment"]

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_rejects_missing_sensors():
    """
    Vérifie qu'une télémétrie sans sensors est rejetée.
    """

    invalid_payload = {
        **VALID_PAYLOAD
    }

    del invalid_payload["sensors"]

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_rejects_negative_vibration():
    """
    vibration possède une contrainte >= 0.
    """

    invalid_payload = {
        **VALID_PAYLOAD,
        "sensors": {
            **VALID_PAYLOAD["sensors"],
            "vibration": -1.0,
        },
    }

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_rejects_invalid_oil_level():
    """
    oil_level doit être compris entre 0 et 100.
    """

    invalid_payload = {
        **VALID_PAYLOAD,
        "sensors": {
            **VALID_PAYLOAD["sensors"],
            "oil_level": 120.0,
        },
    }

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_rejects_invalid_humidity():
    """
    humidity doit être comprise entre 0 et 100.
    """

    invalid_payload = {
        **VALID_PAYLOAD,
        "environment": {
            **VALID_PAYLOAD["environment"],
            "humidity": 150.0,
        },
    }

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_rejects_extra_field():
    """
    Vérifie que extra="forbid" fonctionne.
    """

    invalid_payload = {
        **VALID_PAYLOAD,
        "unknown_field": "not_allowed",
    }

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        response = await client.post(
            "/ingest",
            json=invalid_payload,
        )

    assert response.status_code == 422