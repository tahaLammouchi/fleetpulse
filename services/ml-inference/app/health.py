# app/health.py
from fastapi import APIRouter

from app.messaging.consumer import get_model_bundle

router = APIRouter()


@router.get("/healthz")
async def healthz():
    return {"status": "ok"}


@router.get("/readyz")
async def readyz():
    try:
        get_model_bundle()
        return {"status": "ready"}
    except (FileNotFoundError, ValueError):
        return {"status": "not_ready"}