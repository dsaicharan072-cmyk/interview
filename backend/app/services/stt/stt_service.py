from datetime import datetime, timezone
import logging
from typing import Optional
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.provider_usage import ProviderUsage
from app.services.stt.faster_whisper import FasterWhisperProvider
from app.services.stt.groq_whisper import GroqWhisperProvider
from app.services.stt.interface import STTProvider, STTResponse
from app.services.stt.mock_stt import MockSTTProvider

logger = logging.getLogger(__name__)


class STTService:
    """
    Speech-to-Text coordinator providing:
    - Zero audio storage guarantee (all audio processed in volatile memory and discarded)
    - Groq Whisper primary + faster-whisper / mock fallback
    - Usage telemetry tracking in provider_usage table
    """

    def __init__(self):
        self.mock_provider = MockSTTProvider()
        self.groq_provider = GroqWhisperProvider()
        self.faster_provider = FasterWhisperProvider()

    def _get_provider_chain(self) -> list[STTProvider]:
        if settings.MOCK_PROVIDERS:
            return [self.mock_provider]

        chain = []
        if settings.GROQ_API_KEY:
            chain.append(self.groq_provider)
        chain.append(self.faster_provider)
        chain.append(self.mock_provider)
        return chain

    async def _record_usage(self, provider_name: str, is_error: bool = False, is_rate_limited: bool = False):
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(ProviderUsage).where(
                    ProviderUsage.date == today_str,
                    ProviderUsage.provider == provider_name,
                    ProviderUsage.kind == "stt",
                )
                record = (await db.execute(stmt)).scalar_one_or_none()
                if record:
                    record.requests += 1
                    if is_error:
                        record.errors += 1
                    if is_rate_limited:
                        record.rate_limited += 1
                else:
                    new_record = ProviderUsage(
                        date=today_str,
                        provider=provider_name,
                        kind="stt",
                        requests=1,
                        errors=1 if is_error else 0,
                        rate_limited=1 if is_rate_limited else 0,
                    )
                    db.add(new_record)
                await db.commit()
        except Exception as e:
            logger.warning(f"Failed to record STT provider usage: {e}")

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        language: Optional[str] = None,
    ) -> STTResponse:
        providers = self._get_provider_chain()
        last_error = None

        for p in providers:
            try:
                result = await p.transcribe(audio_bytes, mime_type, language)
                await self._record_usage(p.name, is_error=False)
                return result
            except Exception as e:
                is_429 = "429" in str(e)
                logger.warning(f"STT provider '{p.name}' failed: {e}. Falling back.")
                await self._record_usage(p.name, is_error=True, is_rate_limited=is_429)
                last_error = e

        logger.error(f"All STT providers failed. Serving fallback transcription.")
        return await self.mock_provider.transcribe(audio_bytes, mime_type, language)


stt_service = STTService()
