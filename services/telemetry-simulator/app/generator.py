import asyncio
import logging
import random
from datetime import datetime, timezone

import httpx

from app.config import settings
from app.profiles import (
    generate_anomaly_reading,
    generate_environment,
    generate_normal_reading,
    initial_mileage_for,
)

logger = logging.getLogger("simulator.generator")


# ============================================================
# Configuration
# ============================================================

# Proportion des lectures qui sont des anomalies injectées.
# Par défaut 3% des lectures seront artificiellement anormales.
# (configurable via ANOMALY_RATE)
ANOMALY_RATE = settings.anomaly_rate


# ============================================================
# Persistent state of a simulated vehicle
# ============================================================

class VehicleSimState:
    """
    État persistant d'un véhicule simulé.

    Cet état est conservé entre deux lectures successives.

    Il contient notamment :
        - vehicle_id
        - vehicle_type
        - current_mileage
        - last_reading_time
        - current_environment

    Le mileage et l'environnement ne sont donc pas recréés
    aléatoirement à chaque télémétrie.
    """

    def __init__(self, vehicle: dict):

        # ----------------------------------------------------
        # Vehicle identity
        # ----------------------------------------------------

        self.vehicle_id: str = vehicle["id"]

        self.vehicle_type: str = vehicle["vehicle_type"]

        # ----------------------------------------------------
        # Mileage
        # ----------------------------------------------------
        #
        # Le kilométrage initial est tiré UNE SEULE FOIS.
        # Ensuite il est augmenté progressivement selon la vitesse.
        #

        self.current_mileage: float = initial_mileage_for(
            self.vehicle_type
        )

        # ----------------------------------------------------
        # Time
        # ----------------------------------------------------

        self.last_reading_time: datetime = datetime.now(
            timezone.utc
        )

        # ----------------------------------------------------
        # Environment
        # ----------------------------------------------------
        #
        # L'environnement initial est généré une seule fois.
        #
        # Il sera conservé pendant plusieurs lectures.
        #

        self.current_environment: dict = generate_environment()

        self.environment_set_at: datetime = (
            self.last_reading_time
        )

    # --------------------------------------------------------
    # Environment refresh
    # --------------------------------------------------------

    def should_refresh_environment(
        self,
        now: datetime,
        ttl_seconds: float = settings.environment_ttl_seconds,
    ) -> bool:
        """
        Vérifie si l'environnement doit être renouvelé.

        Par défaut :
            env TTL (configurable via ENVIRONMENT_TTL_SECONDS).

        La météo ne change donc pas complètement à chaque
        télémétrie.
        """

        return (
            now - self.environment_set_at
        ).total_seconds() >= ttl_seconds


# ============================================================
# Build telemetry payload
# ============================================================

async def build_telemetry_payload(
    state: VehicleSimState,
) -> dict:
    """
    Construit une télémétrie complète pour un véhicule.

    Le payload contient :

        vehicle_id
        timestamp
        mileage
        environment
        sensors

    Une anomalie artificielle est injectée avec une probabilité
    de ANOMALY_RATE.
    """

    # --------------------------------------------------------
    # Current time
    # --------------------------------------------------------

    now = datetime.now(timezone.utc)

    # --------------------------------------------------------
    # Time elapsed since previous reading
    # --------------------------------------------------------

    elapsed_seconds = max(
        0.0,
        (
            now - state.last_reading_time
        ).total_seconds(),
    )

    # --------------------------------------------------------
    # Environment
    # --------------------------------------------------------
    #
    # IMPORTANT :
    #
    # On ne génère PAS une nouvelle météo à chaque télémétrie.
    #
    # L'environnement courant reste actif pendant la durée
    # configurable ENVIRONMENT_TTL_SECONDS (900 s par défaut).
    #
    # Lorsqu'il faut le renouveler, on transmet l'ancien
    # environnement à generate_environment().
    #
    # Cela permet à profiles.py de faire évoluer progressivement
    # les conditions météorologiques.
    #

    if state.should_refresh_environment(now):

        state.current_environment = generate_environment(
            previous=state.current_environment
        )

        state.environment_set_at = now

    # --------------------------------------------------------
    # Decide if this reading is anomalous
    # --------------------------------------------------------

    is_anomaly = (
        random.random() < ANOMALY_RATE
    )

    # --------------------------------------------------------
    # Generate reading
    # --------------------------------------------------------

    if is_anomaly:

        reading = generate_anomaly_reading(
            vehicle_type=state.vehicle_type,
            current_mileage=state.current_mileage,
            elapsed_seconds=elapsed_seconds,
            environment=state.current_environment,
        )

    else:

        reading = generate_normal_reading(
            vehicle_type=state.vehicle_type,
            current_mileage=state.current_mileage,
            elapsed_seconds=elapsed_seconds,
            environment=state.current_environment,
        )

    # --------------------------------------------------------
    # Update persistent state
    # --------------------------------------------------------
    #
    # Le mileage calculé devient le mileage de départ
    # de la prochaine télémétrie.
    #

    state.current_mileage = reading["mileage"]

    state.last_reading_time = now

    # --------------------------------------------------------
    # Build final payload
    # --------------------------------------------------------

    payload = {
        "vehicle_id": state.vehicle_id,

        "timestamp": now.isoformat(),

        "mileage": reading["mileage"],

        "environment": reading["environment"],

        "sensors": reading["sensors"],
    }

    # --------------------------------------------------------
    # Anomaly metadata
    # --------------------------------------------------------
    #
    # Ce champ peut être utilisé pour identifier les données
    # artificiellement anormales lors de l'entraînement ML.
    #

    if is_anomaly:

        payload["anomaly_type"] = (
            reading["anomaly_type"]
        )

    return payload


# ============================================================
# Send telemetry to Ingestion service
# ============================================================

async def send_payload(
    client: httpx.AsyncClient,
    payload: dict,
) -> None:
    """
    Envoie une télémétrie au service Ingestion.
    """

    try:

        response = await client.post(
            f"{settings.ingestion_url}/ingest",
            json=payload,
            timeout=settings.ingestion_timeout_seconds,
        )

        response.raise_for_status()

    except httpx.HTTPError as e:

        logger.warning(
            "Échec d'envoi pour %s: %s",
            payload["vehicle_id"],
            e,
        )


# ============================================================
# Sleep duration
# ============================================================

def _sleep_duration() -> float:
    """
    Retourne le temps d'attente entre deux télémétries.

    Mode normal :
        interval_seconds

    Mode accéléré :
        interval_seconds / acceleration_factor

    Exemple :

        interval_seconds = 20
        acceleration_factor = 10

        => attente réelle = 2 secondes
    """

    if settings.accelerated_mode:

        return (
            settings.interval_seconds
            / settings.acceleration_factor
        )

    return settings.interval_seconds


# ============================================================
# Simulate one vehicle
# ============================================================

async def simulate_vehicle(
    vehicle: dict,
    client: httpx.AsyncClient,
) -> None:
    """
    Boucle infinie simulant un véhicule.

    Pour chaque véhicule :

        1. création de son état persistant
        2. génération d'une télémétrie
        3. envoi vers Ingestion
        4. attente
        5. nouvelle télémétrie
        6. ...

    La boucle continue jusqu'à l'arrêt de l'application.
    """

    # --------------------------------------------------------
    # Create persistent state
    # --------------------------------------------------------

    state = VehicleSimState(vehicle)

    logger.info(
        "Démarrage simulation véhicule %s (%s), "
        "mileage initial=%.1f km",
        state.vehicle_id,
        state.vehicle_type,
        state.current_mileage,
    )

    # --------------------------------------------------------
    # Infinite simulation loop
    # --------------------------------------------------------

    while True:

        # Generate telemetry
        payload = await build_telemetry_payload(
            state
        )

        # Send telemetry
        await send_payload(
            client,
            payload,
        )

        # Wait before next reading
        await asyncio.sleep(
            _sleep_duration()
        )


# ============================================================
# Run simulation for all vehicles
# ============================================================

async def run_simulation(
    vehicles: list[dict],
) -> None:
    """
    Lance la simulation de tous les véhicules en parallèle.

    Chaque véhicule possède sa propre tâche asyncio
    et donc son propre VehicleSimState.
    """

    async with httpx.AsyncClient() as client:

        # ----------------------------------------------------
        # Create one task per vehicle
        # ----------------------------------------------------

        tasks = [
            asyncio.create_task(
                simulate_vehicle(
                    vehicle,
                    client,
                )
            )
            for vehicle in vehicles
        ]

        # ----------------------------------------------------
        # Wait for all simulations
        # ----------------------------------------------------

        try:

            await asyncio.gather(
                *tasks
            )

        except asyncio.CancelledError:

            logger.info(
                "Simulation annulée, "
                "arrêt des %d véhicules simulés.",
                len(tasks),
            )

            # Cancel every vehicle simulation
            for task in tasks:

                task.cancel()

            raise