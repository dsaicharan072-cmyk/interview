import logging
from typing import Optional
from app.services.stt.interface import STTProvider, STTResponse, STTSegment

logger = logging.getLogger(__name__)


class MockSTTProvider(STTProvider):
    """
    Mock STT provider for offline development, CI, and MOCK_PROVIDERS=true.
    Returns high-confidence realistic speech transcriptions without external API calls.
    """

    name = "mock_stt"

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        language: Optional[str] = None,
    ) -> STTResponse:
        # Default mock utterance
        text = "I would use a hash map to count the remainder frequencies in O(N) time."
        detected_lang = language or "en"
        confidence = 0.92

        return STTResponse(
            text=text,
            language=detected_lang,
            confidence=confidence,
            duration_s=3.5,
            segments=[
                STTSegment(
                    id=0,
                    start=0.0,
                    end=3.5,
                    text=text,
                    avg_logprob=-0.15,
                    no_speech_prob=0.02,
                    compression_ratio=1.1,
                )
            ],
        )
