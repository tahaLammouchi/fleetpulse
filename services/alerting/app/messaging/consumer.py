# app/consumer.py
import json
import logging

import aio_pika
from aio_pika import ExchangeType
from pydantic import ValidationError

from app.alert_client import DuplicateAlertError, create_alert
from app.config import settings
from app.messaging.publisher import publish_alert_created
from app.schemas import AnomalyScoreEvent, CreateAlertRequest
from app.threshold_client import get_threshold
from app.vehicle_client import get_vehicle_type

logger = logging.getLogger("alerting.consumer")


async def on_anomaly_score_message(
    message: aio_pika.IncomingMessage,
) -> None:

    async with message.process(requeue=False):

        # ============================================================
        # 1. Décodage JSON
        # ============================================================

        raw_body = message.body.decode()

        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as e:
            logger.error(
                "Message JSON invalide, envoi en DLQ: %s",
                e,
            )
            raise

        # ============================================================
        # 2. Validation du payload
        # ============================================================

        try:
            event = AnomalyScoreEvent(**payload)
        except ValidationError as e:
            logger.error(
                "Payload anomaly_score non conforme, envoi en DLQ: %s",
                e,
            )
            raise

        # ============================================================
        # 3. Résolution du type de véhicule
        # ============================================================

        try:
            vehicle_type = await get_vehicle_type(event.vehicle_id)

        except Exception as e:
            logger.error(
                "Impossible de résoudre le type du véhicule %s: %s",
                event.vehicle_id,
                e,
            )
            raise

        # ============================================================
        # 4. Récupération du seuil
        # ============================================================

        try:
            threshold = await get_threshold(
                vehicle_type,
                event.model_version,
            )

        except Exception as e:
            logger.error(
                "Impossible de déterminer le seuil pour véhicule "
                "%s (type=%s, model=%s): %s",
                event.vehicle_id,
                vehicle_type,
                event.model_version,
                e,
            )
            raise

        # ============================================================
        # 5. Comparaison score / seuil
        # ============================================================

        if event.score <= threshold:

            logger.debug(
                "Score %.4f sous le seuil %.4f pour véhicule %s, "
                "aucune alerte",
                event.score,
                threshold,
                event.vehicle_id,
            )

            return

        logger.info(
            "Score %.4f DÉPASSE le seuil %.4f pour véhicule %s "
            "-> création/mise à jour d'alerte",
            event.score,
            threshold,
            event.vehicle_id,
        )

        # ============================================================
        # 6. Construction de la requête Fleet API
        # ============================================================

        create_request = CreateAlertRequest(
            vehicleId=event.vehicle_id,
            anomalyScoreValue=event.score,
            modelVersion=event.model_version,
            triggeredAt=event.timestamp,
        )

        # ============================================================
        # 7. Création OU mise à jour de l'alerte
        # ============================================================

        try:

            result = await create_alert(create_request)

        except DuplicateAlertError:

            logger.info(
                "Alerte déjà existante pour véhicule %s, "
                "score non aggravé -> ignoré",
                event.vehicle_id,
            )

            return

        except Exception as e:

            logger.error(
                "Échec de création/mise à jour d'alerte "
                "pour véhicule %s: %s",
                event.vehicle_id,
                e,
            )

            raise

        # ============================================================
        # 8. IMPORTANT :
        # Publier UNIQUEMENT si l'alerte a été CRÉÉE
        # ============================================================

        if not result.created:

            logger.info(
                "Alerte %s mise à jour pour véhicule %s "
                "-> aucune notification publiée",
                result.alert.id,
                event.vehicle_id,
            )

            return

        # ============================================================
        # 9. Nouvelle alerte -> publication Notification
        # ============================================================

        logger.info(
            "Nouvelle alerte %s créée pour véhicule %s "
            "-> publication vers Notification",
            result.alert.id,
            event.vehicle_id,
        )

        try:

            await publish_alert_created(
                result.alert,
                threshold,
            )

        except Exception as e:

            logger.error(
                "Alerte %s créée mais échec de publication "
                "vers Notification: %s",
                result.alert.id,
                e,
            )

            raise


async def start_consumer() -> aio_pika.RobustConnection:
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)

    anomaly_exchange = await channel.declare_exchange(
        settings.anomaly_scores_exchange, ExchangeType.TOPIC, durable=True
    )
    anomaly_dlx = await channel.declare_exchange(
        settings.anomaly_scores_dlx, ExchangeType.TOPIC, durable=True
    )

    dlq = await channel.declare_queue(settings.anomaly_scores_dlq, durable=True)
    await dlq.bind(anomaly_dlx, routing_key=settings.anomaly_scores_dlq)

    queue = await channel.declare_queue(
        settings.anomaly_scores_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": settings.anomaly_scores_dlx,
            "x-dead-letter-routing-key": settings.anomaly_scores_dlq,
        },
    )
    await queue.bind(anomaly_exchange, routing_key="vehicle.*")

    await queue.consume(on_anomaly_score_message)
    logger.info("Consumer Alerting démarré, écoute sur %s", settings.anomaly_scores_queue)

    return connection