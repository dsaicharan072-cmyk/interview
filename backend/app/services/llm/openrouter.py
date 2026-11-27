import json
import logging
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel
from app.core.config import settings
from app.services.llm.interface import LLMMessage, LLMProvider, LLMResponse, LLMTier, LLMUsage

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class OpenRouterProvider(LLMProvider):
    name = "openrouter"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENROUTER_API_KEY
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    def _get_model(self, tier: LLMTier) -> str:
        if tier == LLMTier.STRONG:
            return settings.OPENROUTER_MODEL_STRONG
        return settings.OPENROUTER_MODEL_FAST

    async def generate_text(
        self,
        messages: List[LLMMessage],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        model = self._get_model(tier)
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is not configured")

        payload = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://college.edu/ai-interview",
            "X-Title": "College AI Technical Interview Platform",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.base_url, json=payload, headers=headers)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("OpenRouter Rate Limit Exceeded (429)", request=resp.request, response=resp)
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError("OpenRouter returned empty choices")

        text = choices[0].get("message", {}).get("content", "")
        usage_meta = data.get("usage", {})
        usage = LLMUsage(
            prompt_tokens=usage_meta.get("prompt_tokens", 0),
            completion_tokens=usage_meta.get("completion_tokens", 0),
            total_tokens=usage_meta.get("total_tokens", 0),
        )

        return LLMResponse(
            content=text,
            model=model,
            provider=self.name,
            usage=usage,
            finish_reason=choices[0].get("finish_reason"),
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
            raise ValueError("OPENROUTER_API_KEY is not configured")

        sys_directive = f"\nYou MUST return a valid JSON object matching schema {schema.__name__}. No markdown code fences."
        formatted_msgs = [{"role": m.role, "content": m.content} for m in messages]
        formatted_msgs.append({"role": "system", "content": sys_directive})

        payload = {
            "model": model,
            "messages": formatted_msgs,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=35.0) as client:
            resp = await client.post(self.base_url, json=payload, headers=headers)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("OpenRouter Rate Limit Exceeded (429)", request=resp.request, response=resp)
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError("OpenRouter returned empty choices")

        raw_text = choices[0].get("message", {}).get("content", "")
        parsed = json.loads(raw_text)
        return schema.model_validate(parsed)
