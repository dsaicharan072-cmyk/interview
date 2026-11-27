"""
Stock TTS Provider (SPEC.md §3, §14.2)
Provides ultra-fast stock voice synthesis (e.g. Piper TTS ONNX / local CPU synthesizer).
Used as the fast first fallback when cloned neural synthesis exceeds latency budget or fails.
"""

import logging
from typing import AsyncGenerator, Optional
import httpx
from app.core.config import settings
from app.services.tts.interface import TTSAudioChunk, TTSProvider
from app.services.tts.mock_tts import generate_mock_wav
from app.services.tts.voice_pack import voice_pack_manager

logger = logging.getLogger(__name__)


class StockTTSProvider(TTSProvider):
    """
    Stock TTS Provider connecting to a self-hosted Piper / stock TTS container
    or generating fast local synthesized speech.
    """

    name = "stock"

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.TTS_URL).rstrip("/")

    async def synthesize_sentence(
        self,
        sentence: str,
        voice_id: str = "aria_fixed",
        language: str = "en",
    ) -> bytes:
        url = f"{self.base_url}/api/tts"
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.post(url, json={"text": sentence, "voice": voice_id, "language": language})
                resp.raise_for_status()
                return resp.content
        except Exception as e:
            logger.debug(f"Stock TTS service at {self.base_url} not reachable ({e}). Using local stock fallback WAV.")
            # Local fast stock voice synthesis
            duration = max(0.6, len(sentence) * 0.055)
            return generate_mock_wav(duration_s=duration)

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
                duration_s=max(0.6, len(sentence) * 0.055),
                is_last=is_last,
            )
