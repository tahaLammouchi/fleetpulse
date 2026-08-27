from fastapi import FastAPI, HTTPException, status
from pydantic import ValidationError

from app.health import router as health_router
from app.publisher import publish_telemetry
from app.schemas import TelemetryEvent

app = FastAPI(title="Ingestion Service")
app.include_router(health_router)

@app.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
async def ingest(payload: dict):
    try:
        event = TelemetryEvent(**payload)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors())

    await publish_telemetry(event)
    return {"status": "accepted"}