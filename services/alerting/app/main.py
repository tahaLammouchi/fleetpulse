from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.messaging.consumer import start_consumer
from app.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    connection = await start_consumer()

    yield

    # Shutdown
    await connection.close()


app = FastAPI(
    title="Alerting Service",
    lifespan=lifespan,
)

app.include_router(health_router)


@app.get("/")
async def root():
    return {
        "service": "alerting",
        "status": "running",
    }