# app/alert_client.py
import logging

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.auth_client import get_auth_headers
from app.config import settings
from app.schemas import AlertCreateResult, AlertResponse, CreateAlertRequest

logger = logging.getLogger("alerting.alert_client")


class DuplicateAlertError(Exception):
    """Levée si une alerte équivalente existe déjà (409)."""


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(httpx.TransportError),
    reraise=True,
)
async def create_alert(request: CreateAlertRequest) -> AlertCreateResult:
    headers = await get_auth_headers()
    headers["Content-Type"] = "application/json"

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(
            f"{settings.fleet_api_url}/api/alerts",
            json=request.model_dump(mode="json"),
            headers=headers,
        )

        if response.status_code == 409:
            raise DuplicateAlertError(f"Alerte déjà existante pour {request.vehicleId}")

        response.raise_for_status()

        created = response.status_code == 201
        alert = AlertResponse(**response.json())
        return AlertCreateResult(created=created, alert=alert)