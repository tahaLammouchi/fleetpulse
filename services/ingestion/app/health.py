from fastapi import APIRouter
from app.publisher import get_channel

router = APIRouter()

@router.get("/healthz")
async def healthz():
    return {"status": "ok"}

@router.get("/readyz")
async def readyz():
    try:
        await get_channel()
        return {"status": "ready"}
    except Exception:
        return {"status": "not_ready"}, 503