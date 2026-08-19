# app/publisher.py
import logging
import aio_pika
from aio_pika import ExchangeType

from app.config import settings
from app.schemas import AnomalyScoreEvent

logger = logging.getLogger("ml-inference.publisher")

_connection: aio_pika.RobustConnection | None = None
_channel: aio_pika.Channel | None = None
_exchange: aio_pika.Exchange | None = None


async def get_publish_channel():
    global _connection, _channel, _exchange

    if _connection is None or _connection.is_closed:
        _connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        _channel = await _connection.channel()

        # Déclaration idempotente : ne casse rien si déjà créé par un autre service
        _exchange = await _channel.declare_exchange(
            settings.anomaly_scores_exchange, ExchangeType.TOPIC, durable=True
        )

        # DLX de publication (utile si un jour un consumer amont de cet
        # exchange configure une DLQ sur sa propre queue — l'exchange
        # DLX lui-même doit exister pour que la topologie soit complète)
        await _channel.declare_exchange(
            settings.anomaly_scores_dlx, ExchangeType.TOPIC, durable=True
        )

    return _channel, _exchange


async def publish_anomaly_score(event: AnomalyScoreEvent) -> None:
    _, exchange = await get_publish_channel()

    body = event.model_dump_json().encode()
    routing_key = f"vehicle.{event.vehicle_id}"

    await exchange.publish(
        aio_pika.Message(
            body=body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        ),
        routing_key=routing_key,
    )

    logger.info("Score publié pour véhicule %s: %.4f", event.vehicle_id, event.score)


async def close_publisher():
    global _connection
    if _connection and not _connection.is_closed:
        await _connection.close()