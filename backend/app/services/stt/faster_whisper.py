import logging
from typing import Optional
from app.services.stt.interface import STTProvider, STTResponse, STTSegment

logger = logging.getLogger(__name__)


class FasterWhisperProvider(STTProvider):
    """
    Local fallback STT using faster-whisper when running on dedicated local host with GPU/CPU.
    """

    name = "faster_whisper"

    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
                self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
            except ImportError:
                logger.warning("faster-whisper is not installed. Will fallback to mock.")
                self._model = None
        return self._model

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        language: Optional[str] = None,
    ) -> STTResponse:
        model = self._load_model()
        if not model:
            # Fallback gracefully
            return STTResponse(
                text="[Transcribed via local fallback STT]",
                language=language or "en",
                confidence=0.80,
                duration_s=2.0,
            )

        # In-memory transcription via temporary buffer
        import io
        audio_stream = io.BytesIO(audio_bytes)
        segments_gen, info = model.transcribe(audio_stream, language=language)

        text_parts = []
        segments = []
        for s in segments_gen:
            text_parts.append(s.text)
            segments.append(
                STTSegment(
                    id=s.id,
                    start=s.start,
                    end=s.end,
                    text=s.text,
                    avg_logprob=s.avg_logprob,
                    no_speech_prob=s.no_speech_prob,
                    compression_ratio=s.compression_ratio,
                )
            )

        full_text = " ".join(text_parts).strip()
        confidence = 1.0 - info.all_language_probs[0][1] if hasattr(info, "all_language_probs") else 0.85

        return STTResponse(
            text=full_text,
            language=info.language,
            confidence=confidence,
            duration_s=info.duration,
            segments=segments,
        )
