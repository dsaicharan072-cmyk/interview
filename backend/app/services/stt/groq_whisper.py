import math
import logging
from typing import Optional
import httpx
from app.core.config import settings
from app.services.stt.interface import STTProvider, STTResponse, STTSegment

logger = logging.getLogger(__name__)

DOMAIN_VOCABULARY_PROMPT = (
    "array, pointer, linked list, binary search, recursion, dynamic programming, "
    "hash map, stack, queue, tree, binary search tree, graph, BFS, DFS, time complexity, "
    "O(N), O(log N), React, useEffect, useState, props, component, Express, middleware, "
    "REST API, JWT, MongoDB, aggregation, schema, async, await, promise, JavaScript, Python, C++"
)


class GroqWhisperProvider(STTProvider):
    """
    Primary STT Provider using Groq-hosted Whisper (SPEC.md §8.4, §14.3).
    Supports auto-detected languages (English, Hindi, Telugu, Tamil, Kannada)
    with technical vocabulary bias prompt and segment confidence calculation.
    """

    name = "groq_whisper"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GROQ_API_KEY
        self.url = "https://api.groq.com/openai/v1/audio/transcriptions"

    def _compute_confidence(self, segments_data: list) -> float:
        if not segments_data:
            return 0.85

        confidences = []
        for s in segments_data:
            avg_logprob = float(s.get("avg_logprob", -0.3))
            no_speech = float(s.get("no_speech_prob", 0.0))
            # Convert log probability to approximate probability [0, 1]
            prob = math.exp(max(-5.0, min(0.0, avg_logprob)))
            seg_conf = max(0.0, min(1.0, prob * (1.0 - no_speech)))
            confidences.append(seg_conf)

        return sum(confidences) / len(confidences)

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        language: Optional[str] = None,
    ) -> STTResponse:
        if not self.api_key:
            raise ValueError("GROQ_API_KEY is not configured")

        headers = {"Authorization": f"Bearer {self.api_key}"}
        ext = "webm" if "webm" in mime_type else ("wav" if "wav" in mime_type else "ogg")

        data = {
            "model": settings.STT_MODEL or "whisper-large-v3",
            "response_format": "verbose_json",
            "prompt": DOMAIN_VOCABULARY_PROMPT,
        }
        if language:
            data["language"] = language

        files = {
            "file": (f"candidate_speech.{ext}", audio_bytes, mime_type)
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.url, data=data, files=files, headers=headers)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("Groq STT Rate Limit (429)", request=resp.request, response=resp)
            resp.raise_for_status()
            res_data = resp.json()

        text = res_data.get("text", "").strip()
        detected_lang = res_data.get("language", "en")
        duration = float(res_data.get("duration", 0.0))
        raw_segments = res_data.get("segments", [])

        confidence = self._compute_confidence(raw_segments)
        segments = [
            STTSegment(
                id=int(s.get("id", 0)),
                start=float(s.get("start", 0.0)),
                end=float(s.get("end", 0.0)),
                text=s.get("text", "").strip(),
                avg_logprob=float(s.get("avg_logprob", 0.0)),
                no_speech_prob=float(s.get("no_speech_prob", 0.0)),
                compression_ratio=float(s.get("compression_ratio", 1.0)),
            )
            for s in raw_segments
        ]

        return STTResponse(
            text=text,
            language=detected_lang,
            confidence=confidence,
            duration_s=duration,
            segments=segments,
        )
