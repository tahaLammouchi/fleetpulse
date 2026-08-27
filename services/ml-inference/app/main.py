# app/main.py
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.health import router as health_router
from app.messaging.consumer import get_model_bundle, start_consumer
from app.messaging.publisher import close_publisher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ml-inference.main")

_rabbitmq_connection = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _rabbitmq_connection

    # Charge le modèle une seule fois au démarrage (fail-fast si absent)
    get_model_bundle()
    logger.info("Modèle ML chargé avec succès.")

    _rabbitmq_connection = await start_consumer()

    yield

    if _rabbitmq_connection and not _rabbitmq_connection.is_closed:
        await _rabbitmq_connection.close()
    await close_publisher()
    logger.info("Connexions RabbitMQ fermées proprement.")


app = FastAPI(title="ML Inference Service", lifespan=lifespan)
app.include_router(health_router)


@app.get("/")
def root():
    return {"service": "ml-inference", "status": "running"}