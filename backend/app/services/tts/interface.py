from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, List, Optional
from pydantic import BaseModel, Field


class VoiceClip(BaseModel):
    id: str
    text: str
    tags: List[str] = Field(default_factory=list)
    file_path: str
    language: str = "en"
    duration_s: float = 1.0


class TTSAudioChunk(BaseModel):
    sentence_id: int
    text: str
    audio_bytes: bytes
    mime_type: str = "audio/wav"
    duration_s: float = 1.0
    is_last: bool = False


class TTSProvider(ABC):
    """Abstract Base Class for Text-to-Speech Providers."""

    name: str

    @abstractmethod
    async def synthesize_sentence(
        self,
        sentence: str,
        voice_id: str = "aria_fixed",
        language: str = "en",
    ) -> bytes:
        """Synthesize a single sentence to audio bytes (WAV/Opus)."""
        pass

    @abstractmethod
    async def stream_sentences(
        self,
        text: str,
        voice_id: str = "aria_fixed",
    ) -> AsyncGenerator[TTSAudioChunk, None]:
        """Stream sentence-by-sentence audio chunks for low-latency playback."""
        pass
