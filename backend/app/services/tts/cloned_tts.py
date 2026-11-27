"""
Cloned Neural TTS Provider (SPEC.md §3, §14.2)
Communicates with the separate GPU TTS container (POST /synthesize) for zero-shot voice cloning.
Enforces the latency budget (default 1500 ms) and surfaces degradation triggers.
"""

import logging
import time
from typing import AsyncGenerator, Optional
import httpx
from app.core.config import settings
from app.services.tts.interface import TTSAudioChunk, TTSProvider
from app.services.tts.voice_pack import voice_pack_manager

logger = logging.getLogger(__name__)


class TTSProviderError(Exception):
    """Raised when the remote TTS service returns an error or is unreachable."""
    pass


class TTSLatencyBudgetExceededError(TTSProviderError):
    """Raised when TTS synthesis latency exceeds the configured latency budget."""
    def __init__(self, latency_ms: float, budget_ms: int):
        super().__init__(f"TTS latency {latency_ms:.1f}ms breached budget of {budget_ms}ms")
        self.latency_ms = latency_ms
        self.budget_ms = budget_ms


class ClonedTTSProvider(TTSProvider):
    """
    Zero-shot cloned voice TTS provider connecting to the standalone GPU microservice.
    """

    name = "cloned"

    def __init__(self, base_url: Optional[str] = None, latency_budget_ms: Optional[int] = None):
        self.base_url = (base_url or settings.TTS_URL).rstrip("/")
        self.latency_budget_ms = latency_budget_ms or settings.TTS_LATENCY_BUDGET_MS

    async def check_health(self) -> bool:
        """Probe the standalone TTS microservice health endpoint."""
        url = f"{self.base_url}/health"
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(url)
                return resp.status_code == 200
        except Exception:
            return False

    async def synthesize_sentence(
        self,
        sentence: str,
        voice_id: str = "aria_fixed",
        language: str = "en",
    ) -> bytes:
        """
        Synthesize a single spoken sentence. Measures latency against TTS_LATENCY_BUDGET_MS.
        """
        url = f"{self.base_url}/synthesize"
        payload = {
            "text": sentence,
            "voice_id": voice_id,
            "language": language,
        }

        t0 = time.perf_counter()
        try:
            # Set timeout to budget + 500ms safety buffer
            timeout_s = (self.latency_budget_ms + 500) / 1000.0
            async with httpx.AsyncClient(timeout=timeout_s) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                audio_bytes = resp.content
        except httpx.TimeoutException as e:
            latency_ms = (time.perf_counter() - t0) * 1000
            raise TTSLatencyBudgetExceededError(latency_ms, self.latency_budget_ms) from e
        except Exception as e:
            raise TTSProviderError(f"Cloned TTS request failed: {e}") from e

        latency_ms = (time.perf_counter() - t0) * 1000
        if latency_ms > self.latency_budget_ms:
            logger.warning(
                f"Cloned TTS latency ({latency_ms:.1f}ms) breached budget ({self.latency_budget_ms}ms)."
            )
            raise TTSLatencyBudgetExceededError(latency_ms, self.latency_budget_ms)

        return audio_bytes

    async def stream_sentences(
        self,
        text: str,
        voice_id: str = "aria_fixed",
    ) -> AsyncGenerator[TTSAudioChunk, None]:
        sentences = voice_pack_manager.split_into_tts_sentences(text)
        for idx, sentence in enumerate(sentences):
            audio = await self.synthesize_sentence(sentence, voice_id)
            is_last = idx == len(sentences) - 1
            yield TTSAudioChunk(
                sentence_id=idx + 1,
                text=sentence,
                audio_bytes=audio,
                mime_type="audio/wav",
                duration_s=max(0.6, len(sentence) * 0.06),
                is_last=is_last,
            )
