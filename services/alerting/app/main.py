import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.health import router as health_router
from app.messaging.consumer import start_consumer


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(">>> [1] LIFESPAN START", flush=True)

    try:
        print(">>> [2] Appel de start_consumer()", flush=True)

        connection = await start_consumer()

        print(">>> [3] start_consumer() terminé avec succès", flush=True)

        yield

    except Exception as e:
        print(
            f">>> [ERREUR] Exception pendant le startup : {type(e).__name__}: {e}",
            flush=True,
        )
        raise

    finally:
        print(">>> [4] LIFESPAN SHUTDOWN", flush=True)

        if "connection" in locals() and connection:
            try:
                await connection.close()
                print(">>> [5] Connexion RabbitMQ fermée", flush=True)
            except Exception as e:
                print(
                    f">>> [ERREUR] Fermeture RabbitMQ : {type(e).__name__}: {e}",
                    flush=True,
                )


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