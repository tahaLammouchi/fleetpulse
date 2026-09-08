# app/auth_client.py
import logging
import time

import httpx

from app.config import settings

logger = logging.getLogger("notification.auth_client")

_token_cache: dict = {"token": None, "expires_at": 0.0}


async def get_service_token() -> str:
    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 30:
        return _token_cache["token"]

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(
            f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/protocol/openid-connect/token",
            auth=(
                settings.keycloak_client_id,
                settings.keycloak_client_secret,
            ),
            data={
                "grant_type": "client_credentials",
            },
        )
        response.raise_for_status()
        data = response.json()

    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + data["expires_in"]
    return _token_cache["token"]


async def get_auth_headers() -> dict:
    return {"Authorization": f"Bearer {await get_service_token()}"}