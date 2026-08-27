# app/consumer.py
import json
import logging

import aio_pika
import aiosmtplib
from aio_pika import ExchangeType
from pydantic import ValidationError

from app.config import settings
from app.email_sender import send_alert_email
from app.fleet_api_client import get_fleet_manager, get_vehicle_detail
from app.history_publisher import record_notification_history
from app.schemas import AlertEvent, CreateNotificationHistoryRequest

logger = logging.getLogger("notification.consumer")


async def on_alert_message(message: aio_pika.IncomingMessage) -> None:
    async with message.process(requeue=False):
        raw_body = message.body.decode()

        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as e:
            logger.error("Message JSON invalide, envoi en DLQ: %s", e)
            raise

        try:
            alert = AlertEvent(**payload)
        except ValidationError as e:
            logger.error("Payload AlertEvent non conforme, envoi en DLQ: %s", e)
            raise

        try:
            vehicle = await get_vehicle_detail(alert.vehicle_id)
        except Exception as e:
            logger.error("Impossible de résoudre le véhicule %s: %s", alert.vehicle_id, e)
            raise

        manager = await get_fleet_manager(vehicle.fleetId)

        if manager is None:
            # Cas métier valide : flotte sans manager assigné.
            # On enregistre quand même une trace FAILED, pour que ce cas
            # soit visible/auditable plutôt que silencieusement ignoré.
            await record_notification_history(CreateNotificationHistoryRequest(
                alertId=alert.alert_id,
                sentTo="(aucun manager assigné)",
                channel="EMAIL",
                status="FAILED",
            ))
            logger.warning(
                "Alerte %s non notifiée : flotte %s sans manager assigné",
                alert.alert_id, vehicle.fleetId,
            )
            return

        try:
            await send_alert_email(alert, vehicle, manager)
            status = "SENT"
        except (aiosmtplib.SMTPException, OSError) as e:
            logger.error("Échec d'envoi d'email à %s pour alerte %s: %s",
                         manager.email, alert.alert_id, e)
            status = "FAILED"

        await record_notification_history(CreateNotificationHistoryRequest(
            alertId=alert.alert_id,
            sentTo=manager.email,
            channel="EMAIL",
            status=status,
        ))


async def start_consumer() -> aio_pika.RobustConnection:
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)

    alerts_exchange = await channel.declare_exchange(
        settings.alerts_exchange, ExchangeType.TOPIC, durable=True
    )
    alerts_dlx = await channel.declare_exchange(
        settings.alerts_dlx, ExchangeType.TOPIC, durable=True
    )

    dlq = await channel.declare_queue(settings.alerts_dlq, durable=True)
    await dlq.bind(alerts_dlx, routing_key=settings.alerts_dlq)

    queue = await channel.declare_queue(
        settings.alerts_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": settings.alerts_dlx,
            "x-dead-letter-routing-key": settings.alerts_dlq,
        },
    )
    await queue.bind(alerts_exchange, routing_key="vehicle.*")

    await queue.consume(on_alert_message)
    logger.info("Consumer Notification démarré, écoute sur %s", settings.alerts_queue)

    return connection