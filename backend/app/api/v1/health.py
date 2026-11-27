from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.schemas.health import HealthLiveResponse, HealthReadyResponse

router = APIRouter(tags=["Health"])


@router.get("/health/live", response_model=HealthLiveResponse)
async def health_live():
    """Liveness probe indicating the process is alive."""
    return HealthLiveResponse(status="alive")


@router.get("/health/ready", response_model=HealthReadyResponse)
async def health_ready(db: AsyncSession = Depends(get_db)):
    """Readiness probe indicating application and database connectivity."""
    try:
        # Check database connectivity with SELECT 1
        await db.execute(text("SELECT 1"))
        from app.services.tts import tts_service
        return HealthReadyResponse(
            status="ready",
            database="connected",
            mock_mode=settings.MOCK_PROVIDERS,
            providers={
                "stt": settings.STT_PROVIDER,
                "tts": settings.TTS_PROVIDER,
                "execution": settings.EXECUTION_PROVIDER,
                "storage": settings.STORAGE_BACKEND,
            },
            tts_status=tts_service.get_status(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "database": "disconnected", "error": str(exc)},
        )
