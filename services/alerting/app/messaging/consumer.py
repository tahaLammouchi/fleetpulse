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

    print(
        ">>> [MESSAGE] Nouveau message reçu par Alerting",
        flush=True,
    )

    async with message.process(requeue=False):

        # ============================================================
        # 1. Décodage JSON
        # ============================================================

        print(
            ">>> [MESSAGE 1] Décodage JSON...",
            flush=True,
        )

        raw_body = message.body.decode()

        try:
            payload = json.loads(raw_body)

        except json.JSONDecodeError as e:
            print(
                f">>> [ERREUR MESSAGE] JSON invalide : {e}",
                flush=True,
            )

            logger.error(
                "Message JSON invalide, envoi en DLQ: %s",
                e,
            )

            raise

        print(
            ">>> [MESSAGE 1] JSON décodé avec succès",
            flush=True,
        )

        # ============================================================
        # 2. Validation du payload
        # ============================================================

        print(
            ">>> [MESSAGE 2] Validation du payload...",
            flush=True,
        )

        try:
            event = AnomalyScoreEvent(**payload)

        except ValidationError as e:
            print(
                f">>> [ERREUR MESSAGE] Payload invalide : {e}",
                flush=True,
            )

            logger.error(
                "Payload anomaly_score non conforme, envoi en DLQ: %s",
                e,
            )

            raise

        print(
            ">>> [MESSAGE 2] Payload validé",
            flush=True,
        )

        # ============================================================
        # 3. Résolution du type de véhicule
        # ============================================================

        print(
            f">>> [MESSAGE 3] Recherche type véhicule : {event.vehicle_id}",
            flush=True,
        )

        try:
            vehicle_type = await get_vehicle_type(
                event.vehicle_id
            )

        except Exception as e:
            print(
                f">>> [ERREUR MESSAGE] Impossible de résoudre "
                f"le véhicule {event.vehicle_id} : "
                f"{type(e).__name__}: {e}",
                flush=True,
            )

            logger.error(
                "Impossible de résoudre le type du véhicule %s: %s",
                event.vehicle_id,
                e,
            )

            raise

        print(
            f">>> [MESSAGE 3] Type véhicule = {vehicle_type}",
            flush=True,
        )

        # ============================================================
        # 4. Récupération du seuil
        # ============================================================

        print(
            f">>> [MESSAGE 4] Recherche seuil : "
            f"type={vehicle_type}, model={event.model_version}",
            flush=True,
        )

        try:
            threshold = await get_threshold(
                vehicle_type,
                event.model_version,
            )

        except Exception as e:
            print(
                f">>> [ERREUR MESSAGE] Impossible de déterminer "
                f"le seuil : {type(e).__name__}: {e}",
                flush=True,
            )

            logger.error(
                "Impossible de déterminer le seuil pour véhicule "
                "%s (type=%s, model=%s): %s",
                event.vehicle_id,
                vehicle_type,
                event.model_version,
                e,
            )

            raise

        print(
            f">>> [MESSAGE 4] Seuil = {threshold}",
            flush=True,
        )

        # ============================================================
        # 5. Comparaison score / seuil
        # ============================================================

        print(
            f">>> [MESSAGE 5] Comparaison : "
            f"score={event.score} / seuil={threshold}",
            flush=True,
        )

        if event.score <= threshold:

            print(
                f">>> [MESSAGE 5] Score sous le seuil "
                f"-> aucune alerte",
                flush=True,
            )

            logger.debug(
                "Score %.4f sous le seuil %.4f pour véhicule %s, "
                "aucune alerte",
                event.score,
                threshold,
                event.vehicle_id,
            )

            return

        print(
            ">>> [MESSAGE 5] Score DÉPASSE le seuil -> création alerte",
            flush=True,
        )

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

        print(
            ">>> [MESSAGE 6] Construction CreateAlertRequest...",
            flush=True,
        )

        create_request = CreateAlertRequest(
            vehicleId=event.vehicle_id,
            anomalyScoreValue=event.score,
            modelVersion=event.model_version,
            triggeredAt=event.timestamp,
        )

        print(
            ">>> [MESSAGE 6] CreateAlertRequest créé",
            flush=True,
        )

        # ============================================================
        # 7. Création OU mise à jour de l'alerte
        # ============================================================

        print(
            ">>> [MESSAGE 7] Appel Fleet API create_alert()...",
            flush=True,
        )

        try:
            result = await create_alert(create_request)

        except DuplicateAlertError:

            print(
                ">>> [MESSAGE 7] Alerte déjà existante -> ignorée",
                flush=True,
            )

            logger.info(
                "Alerte déjà existante pour véhicule %s, "
                "score non aggravé -> ignoré",
                event.vehicle_id,
            )

            return

        except Exception as e:

            print(
                f">>> [ERREUR MESSAGE 7] create_alert() : "
                f"{type(e).__name__}: {e}",
                flush=True,
            )

            logger.error(
                "Échec de création/mise à jour d'alerte "
                "pour véhicule %s: %s",
                event.vehicle_id,
                e,
            )

            raise

        print(
            f">>> [MESSAGE 7] Fleet API réponse reçue : "
            f"created={result.created}",
            flush=True,
        )

        # ============================================================
        # 8. Publication uniquement si créée
        # ============================================================

        if not result.created:

            print(
                f">>> [MESSAGE 8] Alerte {result.alert.id} "
                f"mise à jour -> aucune notification",
                flush=True,
            )

            logger.info(
                "Alerte %s mise à jour pour véhicule %s "
                "-> aucune notification publiée",
                result.alert.id,
                event.vehicle_id,
            )

            return

        # ============================================================
        # 9. Nouvelle alerte -> Notification
        # ============================================================

        print(
            f">>> [MESSAGE 9] Nouvelle alerte {result.alert.id} "
            f"-> publication Notification",
            flush=True,
        )

        try:

            await publish_alert_created(
                result.alert,
                threshold,
            )

        except Exception as e:

            print(
                f">>> [ERREUR MESSAGE 9] Publication Notification : "
                f"{type(e).__name__}: {e}",
                flush=True,
            )

            logger.error(
                "Alerte %s créée mais échec de publication "
                "vers Notification: %s",
                result.alert.id,
                e,
            )

            raise

        print(
            ">>> [MESSAGE 9] Notification publiée avec succès",
            flush=True,
        )


async def start_consumer() -> aio_pika.RobustConnection:

    print(
        ">>> [CONSUMER 1] start_consumer() APPELÉ",
        flush=True,
    )

    print(
        f">>> [CONSUMER 2] RabbitMQ URL = {settings.rabbitmq_url}",
        flush=True,
    )

    # ================================================================
    # Connexion RabbitMQ
    # ================================================================

    print(
        ">>> [CONSUMER 3] Connexion à RabbitMQ...",
        flush=True,
    )

    try:

        connection = await aio_pika.connect_robust(
            settings.rabbitmq_url
        )

    except Exception as e:

        print(
            f">>> [ERREUR CONSUMER 3] Connexion RabbitMQ échouée : "
            f"{type(e).__name__}: {e}",
            flush=True,
        )

        raise

    print(
        ">>> [CONSUMER 4] Connexion RabbitMQ établie",
        flush=True,
    )

    # ================================================================
    # Channel
    # ================================================================

    print(
        ">>> [CONSUMER 5] Création du channel...",
        flush=True,
    )

    channel = await connection.channel()

    print(
        ">>> [CONSUMER 6] Channel créé",
        flush=True,
    )

    # ================================================================
    # QoS
    # ================================================================

    print(
        ">>> [CONSUMER 7] Configuration QoS...",
        flush=True,
    )

    await channel.set_qos(
        prefetch_count=10
    )

    print(
        ">>> [CONSUMER 8] QoS configuré",
        flush=True,
    )

    # ================================================================
    # Exchange principal
    # ================================================================

    print(
        f">>> [CONSUMER 9] Déclaration exchange : "
        f"{settings.anomaly_scores_exchange}",
        flush=True,
    )

    anomaly_exchange = await channel.declare_exchange(
        settings.anomaly_scores_exchange,
        ExchangeType.TOPIC,
        durable=True,
    )

    print(
        ">>> [CONSUMER 10] Exchange principal déclaré",
        flush=True,
    )

    # ================================================================
    # Dead Letter Exchange
    # ================================================================

    print(
        f">>> [CONSUMER 11] Déclaration DLX : "
        f"{settings.anomaly_scores_dlx}",
        flush=True,
    )

    anomaly_dlx = await channel.declare_exchange(
        settings.anomaly_scores_dlx,
        ExchangeType.TOPIC,
        durable=True,
    )

    print(
        ">>> [CONSUMER 12] DLX déclaré",
        flush=True,
    )

    # ================================================================
    # DLQ
    # ================================================================

    print(
        f">>> [CONSUMER 13] Déclaration DLQ : "
        f"{settings.anomaly_scores_dlq}",
        flush=True,
    )

    dlq = await channel.declare_queue(
        settings.anomaly_scores_dlq,
        durable=True,
    )

    print(
        ">>> [CONSUMER 14] DLQ déclarée",
        flush=True,
    )

    # ================================================================
    # Binding DLQ
    # ================================================================

    print(
        ">>> [CONSUMER 15] Binding DLQ -> DLX...",
        flush=True,
    )

    await dlq.bind(
        anomaly_dlx,
        routing_key=settings.anomaly_scores_dlq,
    )

    print(
        ">>> [CONSUMER 16] Binding DLQ terminé",
        flush=True,
    )

    # ================================================================
    # Queue principale
    # ================================================================

    print(
        f">>> [CONSUMER 17] Déclaration queue : "
        f"{settings.anomaly_scores_queue}",
        flush=True,
    )

    queue = await channel.declare_queue(
        settings.anomaly_scores_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": settings.anomaly_scores_dlx,
            "x-dead-letter-routing-key": settings.anomaly_scores_dlq,
        },
    )

    print(
        ">>> [CONSUMER 18] Queue principale déclarée",
        flush=True,
    )

    # ================================================================
    # Binding queue
    # ================================================================

    print(
        ">>> [CONSUMER 19] Binding queue -> exchange...",
        flush=True,
    )

    await queue.bind(
        anomaly_exchange,
        routing_key="vehicle.*",
    )

    print(
        ">>> [CONSUMER 20] Binding queue terminé",
        flush=True,
    )

    # ================================================================
    # Consumer
    # ================================================================

    print(
        ">>> [CONSUMER 21] Enregistrement du consumer...",
        flush=True,
    )

    await queue.consume(
        on_anomaly_score_message
    )

    print(
        ">>> [CONSUMER 22] Consumer enregistré",
        flush=True,
    )

    # ================================================================
    # SUCCÈS
    # ================================================================

    print(
        f">>> [CONSUMER 23] ✅ Consumer Alerting démarré, "
        f"écoute sur : {settings.anomaly_scores_queue}",
        flush=True,
    )

    logger.info(
        "Consumer Alerting démarré, écoute sur %s",
        settings.anomaly_scores_queue,
    )

    return connection