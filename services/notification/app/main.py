from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.health import router as health_router
from app.consumer import start_consumer


@asynccontextmanager
async def lifespan(app: FastAPI):
    connection = await start_consumer()

    try:
        yield
    finally:
        await connection.close()


app = FastAPI(
    title="Notification Service",
    lifespan=lifespan,
)

app.include_router(health_router)


@app.get("/")
async def root():
    return {
        "service": "notification",
        "status": "running",
    }