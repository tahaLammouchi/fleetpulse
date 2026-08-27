# app/consumer.py
import json
import logging

import aio_pika
from aio_pika import ExchangeType
from pydantic import ValidationError

from app.config import settings
from app.feature_extraction import extract_features
from app.messaging.publisher import publish_anomaly_score
from app.schemas import AnomalyScoreEvent, TelemetryEvent
from models.model_loader import ModelBundle

logger = logging.getLogger("ml-inference.consumer")

_model_bundle: ModelBundle | None = None


def get_model_bundle() -> ModelBundle:
    global _model_bundle
    if _model_bundle is None:
        _model_bundle = ModelBundle(
            version=settings.model_version,
            models_dir=settings.models_dir,
        )
    return _model_bundle


async def on_telemetry_message(message: aio_pika.IncomingMessage) -> None:
    async with message.process(requeue=False):
        raw_body = message.body.decode()

        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as e:
            logger.error("Message JSON invalide, envoi en DLQ: %s", e)
            raise

        try:
            event = TelemetryEvent(**payload)
        except ValidationError as e:
            logger.error(
                "Payload télémétrie non conforme au schéma, envoi en DLQ "
                "(vehicle_id=%s): %s",
                payload.get("vehicle_id", "inconnu"), e,
            )
            raise

        try:
            model_bundle = get_model_bundle()
            features = extract_features(event)
            score = model_bundle.predict_score(features)
        except Exception as e:
            logger.error(
                "Échec du calcul de score pour véhicule %s: %s", event.vehicle_id, e
            )
            raise  # relance -> DLQ, pas de score erroné publié

        score_event = AnomalyScoreEvent(
            vehicle_id=event.vehicle_id,
            timestamp=event.timestamp,
            score=score,
            model_version=model_bundle.version,
        )

        try:
            await publish_anomaly_score(score_event)
        except Exception as e:
            logger.error(
                "Échec de publication du score pour véhicule %s: %s",
                event.vehicle_id, e,
            )
            raise


async def start_consumer() -> aio_pika.RobustConnection:
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=settings.prefetch_count)

    # --- Topologie de l'exchange "telemetry" (déjà partiellement
    # déclarée côté Fleet API/Ingestion — déclaration idempotente ici) ---
    telemetry_exchange = await channel.declare_exchange(
        settings.telemetry_exchange, ExchangeType.TOPIC, durable=True
    )
    telemetry_dlx = await channel.declare_exchange(
        settings.telemetry_dlx, ExchangeType.TOPIC, durable=True
    )

    # --- DLQ propre à ML Inference ---
    dlq = await channel.declare_queue(settings.telemetry_dlq, durable=True)
    await dlq.bind(telemetry_dlx, routing_key=settings.telemetry_dlq)

    # --- Queue de consommation propre à ML Inference ---
    queue = await channel.declare_queue(
        settings.telemetry_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": settings.telemetry_dlx,
            "x-dead-letter-routing-key": settings.telemetry_dlq,
        },
    )
    await queue.bind(telemetry_exchange, routing_key=settings.telemetry_routing_key)

    await queue.consume(on_telemetry_message)
    logger.info(
        "Consumer ML Inference démarré (queue=%s, model_version=%s)",
        settings.telemetry_queue, settings.model_version,
    )

    return connection