"""
Central Text-to-Speech Coordinator (SPEC.md §3, §14.2)
Orchestrates the low-latency TTS degradation hierarchy:
1. Voice-pack clips (0 ms GPU latency) for fixed lines & multilingual flavour tags
2. Content-hash cache hits (0 ms GPU latency)
3. Dynamic cloned neural synthesis streamed sentence-by-sentence
4. Automatic degradation to stock voice (Piper) on latency budget breach (> 1500 ms) or error
5. Terminal fallback to text-only mode with synchronized captions
"""

import asyncio
from datetime import datetime, timezone
import logging
import re
import time
from typing import Any, AsyncGenerator, Dict, Optional
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.provider_usage import ProviderUsage
from app.services.tts.cache import tts_cache
from app.services.tts.cloned_tts import (
    ClonedTTSProvider,
    TTSLatencyBudgetExceededError,
    TTSProviderError,
)
from app.services.tts.interface import TTSAudioChunk, TTSProvider
from app.services.tts.mock_tts import MockTTSProvider, generate_mock_wav
from app.services.tts.off_tts import OffTTSProvider
from app.services.tts.stock_tts import StockTTSProvider
from app.services.tts.voice_pack import voice_pack_manager

logger = logging.getLogger(__name__)


class TTSService:
    """
    Central TTS Service with automatic latency budget degradation
    and admin health observability.
    """

    def __init__(self):
        self.mock_provider = MockTTSProvider()
        self.cloned_provider = ClonedTTSProvider()
        self.stock_provider = StockTTSProvider()
        self.off_provider = OffTTSProvider()

        # Operational state
        self._active_mode: str = settings.TTS_PROVIDER  # "cloned" | "stock" | "off" | "mock"
        self._degradation_count: int = 0
        self._last_degradation_reason: Optional[str] = None
        self._last_latency_ms: float = 0.0

    def get_configured_provider(self) -> str:
        return settings.TTS_PROVIDER

    def get_active_mode(self) -> str:
        return self._active_mode

    def get_status(self) -> Dict[str, Any]:
        """Provides status summary for admin health dashboard and health check."""
        return {
            "configured_provider": settings.TTS_PROVIDER,
            "active_mode": self._active_mode,
            "mock_mode": settings.MOCK_PROVIDERS,
            "latency_budget_ms": settings.TTS_LATENCY_BUDGET_MS,
            "last_latency_ms": round(self._last_latency_ms, 2),
            "model_version": settings.TTS_MODEL_VERSION,
            "degradation_count": self._degradation_count,
            "last_degradation_reason": self._last_degradation_reason,
            "cache": tts_cache.get_stats(),
            "voice_pack_clips_loaded": len(voice_pack_manager.clips_by_id),
        }

    async def _record_usage(self, provider_name: str, is_error: bool = False):
        if settings.MOCK_PROVIDERS:
            return
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(ProviderUsage).where(
                    ProviderUsage.date == today_str,
                    ProviderUsage.provider == provider_name,
                    ProviderUsage.kind == "tts",
                )
                record = (await db.execute(stmt)).scalar_one_or_none()
                if record:
                    record.requests += 1
                    if is_error:
                        record.errors += 1
                    await db.commit()
                else:
                    try:
                        new_record = ProviderUsage(
                            date=today_str,
                            provider=provider_name,
                            kind="tts",
                            requests=1,
                            errors=1 if is_error else 0,
                        )
                        db.add(new_record)
                        await db.commit()
                    except Exception:
                        await db.rollback()
                        record = (await db.execute(stmt)).scalar_one_or_none()
                        if record:
                            record.requests += 1
                            if is_error:
                                record.errors += 1
                            await db.commit()
        except Exception as e:
            logger.debug(f"Failed to record TTS usage: {e}")

    async def stream_spoken_text(
        self,
        text: str,
        voice_id: str = "aria_fixed",
    ) -> AsyncGenerator[TTSAudioChunk, None]:
        """
        Stream synthesized spoken sentences according to the degradation order:
        1. Pre-rendered voice-pack clips (0ms GPU latency)
        2. Content-hash cache hits (0ms GPU latency)
        3. Dynamic cloned TTS (within latency budget)
        4. Stock voice fallback (Piper / local WAV)
        5. Text-only captions
        """
        # If explicitly turned off, yield captions without audio
        if settings.TTS_PROVIDER == "off":
            self._active_mode = "text_only"
            async for chunk in self.off_provider.stream_sentences(text, voice_id):
                yield chunk
            return

        # 1. Check for Multilingual Flavour Tag (e.g. {{flavour:ack:hi}} per SPEC §9.4)
        flavour_match = re.search(r"\{\{flavour:([a-zA-Z]+):([a-zA-Z]+)\}\}", text)
        cleaned_text = text

        if flavour_match:
            action, lang = flavour_match.group(1), flavour_match.group(2)
            clip = voice_pack_manager.get_clip_by_tag(f"flavour_{lang}_{action}") or voice_pack_manager.get_clip_by_tag("flavour")
            if clip:
                flavour_audio = voice_pack_manager.get_clip_audio(clip)
                # Yield flavour clip immediately (0ms)
                yield TTSAudioChunk(
                    sentence_id=0,
                    text=clip.text,
                    audio_bytes=flavour_audio,
                    mime_type="audio/wav",
                    duration_s=clip.duration_s,
                    is_last=False,
                )
            cleaned_text = text.replace(flavour_match.group(0), "").strip()

        # Split remaining text into spoken sentences (<= 20 words each)
        sentences = voice_pack_manager.split_into_tts_sentences(cleaned_text)

        for idx, sentence in enumerate(sentences):
            is_last = idx == len(sentences) - 1

            # 2. Check if sentence matches a pre-rendered voice-pack clip
            clip = voice_pack_manager.get_clip_by_text(sentence) or voice_pack_manager.get_clip_by_tag(sentence.lower())
            if clip:
                audio = voice_pack_manager.get_clip_audio(clip)
                self._active_mode = "cloned" if settings.TTS_PROVIDER == "cloned" else settings.TTS_PROVIDER
                yield TTSAudioChunk(
                    sentence_id=idx + 1,
                    text=sentence,
                    audio_bytes=audio,
                    mime_type="audio/wav",
                    duration_s=clip.duration_s,
                    is_last=is_last,
                )
                continue

            # 3. Check content-hash cache
            cached_audio = tts_cache.get(sentence, voice_id, settings.TTS_MODEL_VERSION)
            if cached_audio:
                self._active_mode = "cloned" if settings.TTS_PROVIDER == "cloned" else settings.TTS_PROVIDER
                yield TTSAudioChunk(
                    sentence_id=idx + 1,
                    text=sentence,
                    audio_bytes=cached_audio,
                    mime_type="audio/wav",
                    duration_s=max(0.6, len(sentence) * 0.06),
                    is_last=is_last,
                )
                continue

            # 4. Synthesize dynamically with automatic degradation hierarchy
            audio = b""
            if settings.MOCK_PROVIDERS:
                self._active_mode = "mock"
                audio = generate_mock_wav(duration_s=max(0.6, len(sentence) * 0.05))
                tts_cache.set(sentence, voice_id, audio, settings.TTS_MODEL_VERSION)
            elif settings.TTS_PROVIDER == "cloned":
                t0 = time.perf_counter()
                try:
                    audio = await self.cloned_provider.synthesize_sentence(sentence, voice_id)
                    self._last_latency_ms = (time.perf_counter() - t0) * 1000
                    self._active_mode = "cloned"
                    tts_cache.set(sentence, voice_id, audio, settings.TTS_MODEL_VERSION)
                    await asyncio.shield(self._record_usage("cloned_tts", is_error=False))
                except (TTSLatencyBudgetExceededError, TTSProviderError, Exception) as e:
                    self._last_latency_ms = (time.perf_counter() - t0) * 1000
                    self._degradation_count += 1
                    self._last_degradation_reason = str(e)
                    logger.warning(
                        f"Cloned TTS degraded to stock fallback: {e}. Active mode -> 'stock_fallback'."
                    )
                    await asyncio.shield(self._record_usage("cloned_tts", is_error=True))
                    # Degradation Step 4: Fall back to stock voice
                    try:
                        self._active_mode = "stock_fallback"
                        audio = await self.stock_provider.synthesize_sentence(sentence, voice_id)
                        await asyncio.shield(self._record_usage("stock_fallback", is_error=False))
                    except Exception as stock_err:
                        # Degradation Step 5: Terminal fallback to text-only mode
                        self._active_mode = "text_only"
                        logger.error(f"Stock TTS fallback failed ({stock_err}). Degrading to text-only mode.")
                        audio = b""
            elif settings.TTS_PROVIDER == "stock":
                try:
                    self._active_mode = "stock"
                    audio = await self.stock_provider.synthesize_sentence(sentence, voice_id)
                    tts_cache.set(sentence, voice_id, audio, settings.TTS_MODEL_VERSION)
                    await asyncio.shield(self._record_usage("stock_tts", is_error=False))
                except Exception as stock_err:
                    self._active_mode = "text_only"
                    logger.error(f"Stock TTS failed ({stock_err}). Falling back to text-only mode.")
                    audio = b""
            else:
                self._active_mode = "text_only"
                audio = b""

            yield TTSAudioChunk(
                sentence_id=idx + 1,
                text=sentence,
                audio_bytes=audio,
                mime_type="audio/wav",
                duration_s=max(0.6, len(sentence) * 0.06) if audio else 0.0,
                is_last=is_last,
            )

    async def synthesize_speech(self, text: str, voice_id: str = "aria_fixed"):
        """Collect all audio chunks into a list."""
        chunks = []
        async for chunk in self.stream_spoken_text(text, voice_id):
            chunks.append(chunk)
        return chunks


tts_service = TTSService()
