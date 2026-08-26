# app/vehicle_client.py
import logging
from typing import Optional
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.auth_client import get_auth_headers
from app.config import settings

logger = logging.getLogger("alerting.vehicle_client")

_vehicle_type_cache: dict[str, str] = {}


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(httpx.TransportError),
    reraise=True,
)
async def get_vehicle_type(vehicle_id) -> Optional[str]:
    vehicle_id_str = str(vehicle_id)
    if vehicle_id_str in _vehicle_type_cache:
        return _vehicle_type_cache[vehicle_id_str]

    headers = await get_auth_headers()

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"{settings.fleet_api_url}/api/vehicles/{vehicle_id_str}", headers=headers
        )
        response.raise_for_status()
        vehicle_type = response.json()["vehicleType"]

    _vehicle_type_cache[vehicle_id_str] = vehicle_type
    return vehicle_type
