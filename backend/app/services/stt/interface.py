from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class STTSegment(BaseModel):
    id: int = 0
    start: float = 0.0
    end: float = 0.0
    text: str = ""
    avg_logprob: float = 0.0
    no_speech_prob: float = 0.0
    compression_ratio: float = 1.0


class STTResponse(BaseModel):
    text: str
    language: str = "en"
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    duration_s: float = 0.0
    segments: List[STTSegment] = Field(default_factory=list)


class STTProvider(ABC):
    """Abstract Base Class for Speech-to-Text Providers."""

    name: str

    @abstractmethod
    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        language: Optional[str] = None,
    ) -> STTResponse:
        """
        Transcribe raw candidate audio in memory.
        Audio buffers must NEVER be written to persistent storage (SPEC.md §14.3).
        """
        pass
