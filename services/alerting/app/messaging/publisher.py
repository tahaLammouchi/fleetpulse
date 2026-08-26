# app/publisher.py
import logging
import aio_pika
from aio_pika import ExchangeType

from app.config import settings
from app.schemas import AlertEvent, AlertResponse

logger = logging.getLogger("alerting.publisher")

_connection: aio_pika.RobustConnection | None = None
_channel: aio_pika.Channel | None = None
_exchange: aio_pika.Exchange | None = None


async def get_publish_channel():
    global _connection, _channel, _exchange

    if _connection is None or _connection.is_closed:
        _connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        _channel = await _connection.channel()
        _exchange = await _channel.declare_exchange(
            settings.alerts_exchange, ExchangeType.TOPIC, durable=True
        )
        await _channel.declare_exchange(
            settings.alerts_dlx, ExchangeType.TOPIC, durable=True
        )

    return _channel, _exchange


def determine_severity(score: float, threshold: float) -> str:
    return "critical" if score >= (threshold + settings.critical_severity_delta) else "warning"


async def publish_alert_created(alert: AlertResponse, threshold: float) -> None:
    event = AlertEvent(
        alert_id=alert.id,
        vehicle_id=alert.vehicleId,
        severity=determine_severity(alert.anomalyScoreValue, threshold),
        anomaly_score=alert.anomalyScoreValue,
        triggered_at=alert.triggeredAt,
    )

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

    logger.info("AlertEvent publié pour véhicule %s (severity=%s)", event.vehicle_id, event.severity)


async def close_publisher():
    global _connection
    if _connection and not _connection.is_closed:
        await _connection.close()