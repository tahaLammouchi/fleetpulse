# app/fleet_api_client.py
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
from app.schemas import ManagerContact, VehicleDetail

logger = logging.getLogger("notification.fleet_api_client")


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(httpx.TransportError),
    reraise=True,
)
async def get_vehicle_detail(vehicle_id) -> VehicleDetail:
    headers = await get_auth_headers()
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"{settings.fleet_api_url}/api/vehicles/{vehicle_id}", headers=headers
        )
        response.raise_for_status()
        data = response.json()
        return VehicleDetail(
            id=data["id"],
            licensePlate=data["licensePlate"],
            fleetId=data["fleetId"],
            fleetName=data["fleetName"],
        )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(httpx.TransportError),
    reraise=True,
)
async def get_fleet_manager(fleet_id) -> ManagerContact | None:
    """
    Récupère le manager assigné à la flotte (relation Fleet.manager).
    Retourne None si la flotte n'a pas encore de manager assigné (cas
    métier valide, cohérent avec manager_id nullable en base).
    """
    headers = await get_auth_headers()
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"{settings.fleet_api_url}/api/fleets/{fleet_id}", headers=headers
        )
        response.raise_for_status()
        data = response.json()

    manager_data = data.get("manager")
    if manager_data is None:
        logger.warning("Flotte %s sans manager assigné, aucune notification possible", fleet_id)
        return None

    return ManagerContact(
        id=manager_data["id"],
        email=manager_data["email"],
        fullName=manager_data["fullName"],
    )