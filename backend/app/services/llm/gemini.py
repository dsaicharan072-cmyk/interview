import json
import logging
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel
from app.core.config import settings
from app.services.llm.interface import LLMMessage, LLMProvider, LLMResponse, LLMTier, LLMUsage

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def _get_model(self, tier: LLMTier) -> str:
        if tier == LLMTier.STRONG:
            return settings.GEMINI_MODEL_STRONG
        return settings.GEMINI_MODEL_FAST

    async def generate_text(
        self,
        messages: List[LLMMessage],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        model = self._get_model(tier)
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured")

        contents = []
        for msg in messages:
            role = "user" if msg.role in ("user", "system") else "model"
            contents.append({"role": role, "parts": [{"text": msg.content}]})

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        url = f"{self.base_url}/{model}:generateContent?key={self.api_key}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("Gemini Rate Limit Exceeded (429)", request=resp.request, response=resp)
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned empty candidates")

        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        usage_meta = data.get("usageMetadata", {})
        usage = LLMUsage(
            prompt_tokens=usage_meta.get("promptTokenCount", 0),
            completion_tokens=usage_meta.get("candidatesTokenCount", 0),
            total_tokens=usage_meta.get("totalTokenCount", 0),
        )

        return LLMResponse(
            content=text,
            model=model,
            provider=self.name,
            usage=usage,
            finish_reason=candidates[0].get("finishReason"),
        )

    async def generate_json(
        self,
        messages: List[LLMMessage],
        schema: Type[T],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> T:
        model = self._get_model(tier)
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured")

        contents = []
        for msg in messages:
            role = "user" if msg.role in ("user", "system") else "model"
            contents.append({"role": role, "parts": [{"text": msg.content}]})

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
            },
        }

        url = f"{self.base_url}/{model}:generateContent?key={self.api_key}"
        async with httpx.AsyncClient(timeout=35.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("Gemini Rate Limit Exceeded (429)", request=resp.request, response=resp)
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned empty candidates")

        raw_text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        parsed = json.loads(raw_text)
        return schema.model_validate(parsed)
