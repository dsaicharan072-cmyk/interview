"""
Text-Only / Off TTS Provider (SPEC.md §14.2)
Used when voice synthesis is disabled or as the terminal fallback in the degradation hierarchy.
Delivers live text captions over WebSocket with zero audio generation.
"""

import logging
from typing import AsyncGenerator
from app.services.tts.interface import TTSAudioChunk, TTSProvider
from app.services.tts.voice_pack import voice_pack_manager

logger = logging.getLogger(__name__)


class OffTTSProvider(TTSProvider):
    """
    Text-only provider. Generates zero audio bytes while preserving
    sentence segmentation and caption delivery for the candidate.
    """

    name = "off"

    async def synthesize_sentence(
        self,
        sentence: str,
        voice_id: str = "aria_fixed",
        language: str = "en",
    ) -> bytes:
        return b""

    async def stream_sentences(
        self,
        text: str,
        voice_id: str = "aria_fixed",
    ) -> AsyncGenerator[TTSAudioChunk, None]:
        sentences = voice_pack_manager.split_into_tts_sentences(text)
        for idx, sentence in enumerate(sentences):
            is_last = idx == len(sentences) - 1
            yield TTSAudioChunk(
                sentence_id=idx + 1,
                text=sentence,
                audio_bytes=b"",
                mime_type="audio/wav",
                duration_s=0.0,
                is_last=is_last,
            )
