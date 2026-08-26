# app/threshold_client.py
import logging
import time
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.auth_client import get_auth_headers
from app.config import settings
from app.schemas import AlertThresholdResponse

logger = logging.getLogger("alerting.threshold_client")


class ThresholdCache:
    """
    Cache en mémoire des seuils, indexé par (vehicle_type, model_version).
    Rafraîchi périodiquement plutôt qu'interrogé à chaque message reçu.
    """

    def __init__(self):
        self._cache: dict[tuple[Optional[str], str], float] = {}
        self._last_refresh: float = 0.0

    def is_stale(self) -> bool:
        return (time.time() - self._last_refresh) > settings.threshold_cache_ttl_seconds

    def get(self, vehicle_type: Optional[str], model_version: str) -> Optional[float]:
        specific = self._cache.get((vehicle_type, model_version))
        if specific is not None:
            return specific
        return self._cache.get((None, model_version))

    def replace_all(self, thresholds: list[AlertThresholdResponse]) -> None:
        self._cache = {
            (t.vehicleType, t.modelVersion): t.thresholdValue for t in thresholds
        }
        self._last_refresh = time.time()
        logger.info("Cache des seuils rafraîchi : %d entrées", len(self._cache))


_cache = ThresholdCache()


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(httpx.TransportError),
    reraise=True,
)
async def _fetch_thresholds_from_fleet_api() -> list[AlertThresholdResponse]:
    headers = await get_auth_headers()

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"{settings.fleet_api_url}/api/alert-thresholds", headers=headers
        )
        response.raise_for_status()
        return [AlertThresholdResponse(**item) for item in response.json()]


async def get_threshold(vehicle_type: Optional[str], model_version: str) -> float:
    if _cache.is_stale() or not _cache._cache:
        try:
            thresholds = await _fetch_thresholds_from_fleet_api()
            _cache.replace_all(thresholds)
        except httpx.HTTPError as e:
            logger.warning(
                "Échec du rafraîchissement des seuils, utilisation du cache existant : %s", e
            )
            if not _cache._cache:
                raise

    threshold = _cache.get(vehicle_type, model_version)
    if threshold is None:
        raise ValueError(
            f"Aucun seuil trouvé pour vehicle_type={vehicle_type}, "
            f"model_version={model_version}, y compris en repli global"
        )
    return threshold