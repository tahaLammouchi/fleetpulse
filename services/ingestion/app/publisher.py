# app/publisher.py
import aio_pika

from app.config import settings
from app.schemas import TelemetryEvent

_connection = None
_channel = None
_exchange = None

async def get_channel():
    global _connection, _channel, _exchange
    if _connection is None or _connection.is_closed:
        _connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        _channel = await _connection.channel()
        _exchange = await _channel.declare_exchange(
            settings.telemetry_exchange, aio_pika.ExchangeType.TOPIC, durable=True
        )
    return _channel, _exchange

async def publish_telemetry(event: TelemetryEvent):
    _, exchange = await get_channel()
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