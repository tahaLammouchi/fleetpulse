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
async def record_notification_history(
    request: CreateNotificationHistoryRequest,
) -> None:

    print(">>> [HISTORY 1] record_notification_history() APPELÉ", flush=True)

    print(
        f">>> [HISTORY 2] Alerte={request.alertId}, "
        f"destinataire={request.sentTo}, "
        f"channel={request.channel}, "
        f"status={request.status}",
        flush=True,
    )

    print(">>> [HISTORY 3] Récupération du token Keycloak...", flush=True)

    headers = await get_auth_headers()

    print(">>> [HISTORY 4] Headers d'authentification récupérés", flush=True)

    headers["Content-Type"] = "application/json"

    url = f"{settings.fleet_api_url}/api/notifications-history"

    print(
        f">>> [HISTORY 5] Envoi de l'historique vers : {url}",
        flush=True,
    )

    print(
        f">>> [HISTORY 6] Payload : {request.model_dump()}",
        flush=True,
    )

    async with httpx.AsyncClient(timeout=5.0) as client:

        print(">>> [HISTORY 7] Connexion HTTP vers Fleet API...", flush=True)

        response = await client.post(
            url,
            json=request.model_dump(mode="json"),
            headers=headers,
        )

        print(
            f">>> [HISTORY 8] Réponse Fleet API : "
            f"HTTP {response.status_code}",
            flush=True,
        )

        print(
            f">>> [HISTORY 9] Réponse body : {response.text}",
            flush=True,
        )

        response.raise_for_status()

    print(
        f">>> [HISTORY 10] ✅ Historique enregistré pour "
        f"{request.sentTo} (status={request.status})",
        flush=True,
    )

    logger.info(
        "Historique enregistré pour %s (status=%s)",
        request.sentTo,
        request.status,
    )
