# app/main.py

import asyncio
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.config import settings
from app.generator import run_simulation
from app.health import router as health_router

logger = logging.getLogger("simulator.main")


# ============================================================
# Keycloak
# ============================================================

async def get_service_token() -> str:
    """
    Obtient un access token Keycloak avec
    le flow client_credentials et HTTP Basic Auth.
    """

    token_url = (
        f"{settings.keycloak_url}"
        f"/realms/{settings.keycloak_realm}"
        "/protocol/openid-connect/token"
    )

    async with httpx.AsyncClient() as client:

        response = await client.post(
            token_url,

            # Même configuration que Postman :
            # Authorization -> Basic Auth
            auth=(
                settings.keycloak_client_id,
                settings.keycloak_client_secret,
            ),

            # Body -> x-www-form-urlencoded
            data={
                "grant_type": "client_credentials",
            },

            timeout=settings.fleet_api_timeout_seconds,
        )

        response.raise_for_status()

        data = response.json()

        return data["access_token"]


# ============================================================
# Fetch vehicles
# ============================================================

async def fetch_vehicles() -> list[dict]:
    """
    Récupère les véhicules depuis Fleet API.

    Seuls les véhicules ACTIVE sont simulés.
    """

    token = await get_service_token()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    url = (
        f"{settings.fleet_api_url}"
        "/api/vehicles?status=ACTIVE&size=100"
    )

    async with httpx.AsyncClient() as client:

        response = await client.get(
            url,
            headers=headers,
            timeout=settings.fleet_api_timeout_seconds,
        )

        response.raise_for_status()

        data = response.json()

    vehicles = []

    for vehicle in data["content"]:
        vehicles.append(
            {
                "id": vehicle["id"],
                "vehicle_type": vehicle["vehicleType"]
            }
        )

    logger.info(
        "%d véhicules ACTIVE récupérés",
        len(vehicles),
    )

    return vehicles


# ============================================================
# Application lifespan
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info(
        "Démarrage du Telemetry Simulator"
    )

    vehicles = await fetch_vehicles()

    if not vehicles:

        logger.warning(
            "Aucun véhicule ACTIVE trouvé"
        )

        yield

        return

    simulation_task = asyncio.create_task(
        run_simulation(vehicles)
    )

    try:

        yield

    finally:

        logger.info(
            "Arrêt du Telemetry Simulator"
        )

        simulation_task.cancel()

        try:
            await simulation_task
        except asyncio.CancelledError:
            pass


# ============================================================
# FastAPI
# ============================================================

app = FastAPI(
    title="Telemetry Simulator",
    lifespan=lifespan,
)

app.include_router(
    health_router
)