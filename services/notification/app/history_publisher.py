# app/history_publisher.py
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
from app.schemas import CreateNotificationHistoryRequest

logger = logging.getLogger("notification.history_publisher")


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(httpx.TransportError),
    reraise=True,
)
async def record_notification_history(request: CreateNotificationHistoryRequest) -> None:
    headers = await get_auth_headers()
    headers["Content-Type"] = "application/json"

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(
            f"{settings.fleet_api_url}/api/notifications-history",
            json=request.model_dump(),
            headers=headers,
        )
        response.raise_for_status()

    logger.info("Historique enregistré pour %s (status=%s)", request.sentTo, request.status)