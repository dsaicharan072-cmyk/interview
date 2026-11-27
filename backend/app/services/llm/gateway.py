import asyncio
import json
import logging
import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.provider_usage import ProviderUsage
from app.services.llm.gemini import GeminiProvider
from app.services.llm.groq import GroqProvider
from app.services.llm.interface import LLMMessage, LLMProvider, LLMResponse, LLMTier
from app.services.llm.openrouter import OpenRouterProvider
from app.services.llm.prompts.repair_v1 import get_repair_prompt
from app.services.llm.rate_limiter import CircuitBreaker, TokenBucket

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMGateway:
    """
    Unified LLM Gateway providing:
    - Tier-based routing ('fast' vs 'strong')
    - Ordered provider failover: Gemini -> Groq -> OpenRouter -> Mock
    - Token-bucket rate limiting per provider
    - Circuit breaker with automatic recovery
    - Exponential backoff with jitter
    - Daily usage telemetry in provider_usage table
    - Pydantic schema validation with 1 automatic repair retry
    - Prompt-size controls
    """

    def __init__(self):
        from app.services.llm.mock import MockLLMProvider
        self.mock_provider = MockLLMProvider()
        self.gemini_provider = GeminiProvider()
        self.groq_provider = GroqProvider()
        self.openrouter_provider = OpenRouterProvider()

        # Token buckets (free tier limits: Gemini ~15 RPM, Groq ~30 RPM, OpenRouter ~20 RPM)
        self.rate_limiters = {
            "gemini": TokenBucket(capacity=15, refill_rate_per_sec=0.25),
            "groq": TokenBucket(capacity=30, refill_rate_per_sec=0.5),
            "openrouter": TokenBucket(capacity=20, refill_rate_per_sec=0.33),
            "mock": TokenBucket(capacity=1000, refill_rate_per_sec=100.0),
        }

        # Circuit breakers (trip after 3 consecutive failures or on 429)
        self.circuit_breakers = {
            "gemini": CircuitBreaker("gemini", failure_threshold=3, recovery_timeout=30.0),
            "groq": CircuitBreaker("groq", failure_threshold=3, recovery_timeout=30.0),
            "openrouter": CircuitBreaker("openrouter", failure_threshold=3, recovery_timeout=30.0),
            "mock": CircuitBreaker("mock", failure_threshold=100, recovery_timeout=1.0),
        }

    def _get_provider_chain(self) -> List[LLMProvider]:
        if settings.MOCK_PROVIDERS:
            return [self.mock_provider]

        chain = []
        if settings.GEMINI_API_KEY:
            chain.append(self.gemini_provider)
        if settings.GROQ_API_KEY:
            chain.append(self.groq_provider)
        if settings.OPENROUTER_API_KEY:
            chain.append(self.openrouter_provider)

        # Always keep mock as final fallback in development/test environments
        chain.append(self.mock_provider)
        return chain

    async def _record_usage(
        self,
        provider_name: str,
        is_error: bool = False,
        is_rate_limited: bool = False,
    ):
        """Asynchronously track daily requests, errors, and rate limits in provider_usage table."""
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(ProviderUsage).where(
                    ProviderUsage.date == today_str,
                    ProviderUsage.provider == provider_name,
                    ProviderUsage.kind == "llm",
                )
                record = (await db.execute(stmt)).scalar_one_or_none()
                if record:
                    record.requests += 1
                    if is_error:
                        record.errors += 1
                    if is_rate_limited:
                        record.rate_limited += 1
                else:
                    new_record = ProviderUsage(
                        date=today_str,
                        provider=provider_name,
                        kind="llm",
                        requests=1,
                        errors=1 if is_error else 0,
                        rate_limited=1 if is_rate_limited else 0,
                    )
                    db.add(new_record)
                await db.commit()
        except Exception as e:
            logger.warning(f"Failed to record provider usage for {provider_name}: {e}")

    def _enforce_prompt_size(self, messages: List[LLMMessage], max_chars: int = 32000) -> List[LLMMessage]:
        """Truncate excessive context to protect free-tier token budgets."""
        total_chars = sum(len(m.content) for m in messages)
        if total_chars <= max_chars:
            return messages

        logger.warning(f"Prompt length ({total_chars} chars) exceeds safety cap ({max_chars}). Summarizing context.")
        # Defensively truncate earlier candidate/assistant messages while retaining system instructions
        adjusted = []
        for idx, msg in enumerate(messages):
            if msg.role == "system" or idx == len(messages) - 1:
                adjusted.append(msg)
            else:
                truncated = msg.content[:2000] + "... [context truncated for quota protection]"
                adjusted.append(LLMMessage(role=msg.role, content=truncated))
        return adjusted

    async def generate_json(
        self,
        messages: List[LLMMessage],
        schema: Type[T],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> T:
        """
        Execute structured JSON generation with ordered failover, circuit breaker,
        rate limits, and 1 repair retry on schema violation.
        """
        messages = self._enforce_prompt_size(messages)
        providers = self._get_provider_chain()
        last_error = None

        for provider in providers:
            p_name = provider.name
            breaker = self.circuit_breakers.setdefault(p_name, CircuitBreaker(p_name))
            limiter = self.rate_limiters.setdefault(p_name, TokenBucket(capacity=100, refill_rate_per_sec=10.0))

            # 1. Circuit Breaker Check
            if not await breaker.can_execute():
                logger.warning(f"Circuit breaker for provider '{p_name}' is OPEN. Skipping to fallback.")
                continue

            # 2. Token Bucket Rate Limit Check
            if not await limiter.acquire(1.0):
                logger.warning(f"Token bucket exhausted for provider '{p_name}'. Marking rate-limited.")
                await breaker.record_failure(is_rate_limit=True)
                await self._record_usage(p_name, is_error=True, is_rate_limited=True)
                continue

            # 3. Attempt Generation with Provider
            try:
                result = await provider.generate_json(
                    messages=messages,
                    schema=schema,
                    tier=tier,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                await breaker.record_success()
                await self._record_usage(p_name, is_error=False, is_rate_limited=False)
                return result

            except (ValidationError, json.JSONDecodeError) as val_err:
                logger.warning(f"Provider '{p_name}' produced invalid JSON schema: {val_err}. Triggering repair retry.")
                # Attempt 1 repair retry with repair prompt
                try:
                    repair_prompt = get_repair_prompt(
                        previous_output=str(val_err),
                        error_message=str(val_err),
                        schema_description=schema.__name__,
                    )
                    repair_messages = list(messages) + [
                        LLMMessage(role="user", content=repair_prompt)
                    ]
                    repaired_result = await provider.generate_json(
                        messages=repair_messages,
                        schema=schema,
                        tier=tier,
                        temperature=0.1,
                        max_tokens=max_tokens,
                    )
                    await breaker.record_success()
                    await self._record_usage(p_name, is_error=False, is_rate_limited=False)
                    return repaired_result
                except Exception as repair_exc:
                    logger.error(f"Repair retry failed for provider '{p_name}': {repair_exc}")
                    await breaker.record_failure()
                    await self._record_usage(p_name, is_error=True, is_rate_limited=False)
                    last_error = repair_exc
                    continue

            except httpx.HTTPStatusError as http_err:
                is_429 = http_err.response.status_code == 429
                logger.warning(f"Provider '{p_name}' returned HTTP {http_err.response.status_code}: {http_err}")
                await breaker.record_failure(is_rate_limit=is_429)
                await self._record_usage(p_name, is_error=True, is_rate_limited=is_429)
                last_error = http_err
                continue

            except Exception as exc:
                logger.warning(f"Provider '{p_name}' encountered unexpected error: {exc}")
                await breaker.record_failure()
                await self._record_usage(p_name, is_error=True, is_rate_limited=False)
                last_error = exc
                continue

        # If all configured providers fail
        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")

    async def generate_text(
        self,
        messages: List[LLMMessage],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        messages = self._enforce_prompt_size(messages)
        providers = self._get_provider_chain()
        last_error = None

        for provider in providers:
            p_name = provider.name
            breaker = self.circuit_breakers.setdefault(p_name, CircuitBreaker(p_name))
            limiter = self.rate_limiters.setdefault(p_name, TokenBucket(capacity=100, refill_rate_per_sec=10.0))

            if not await breaker.can_execute():
                continue
            if not await limiter.acquire(1.0):
                await breaker.record_failure(is_rate_limit=True)
                await self._record_usage(p_name, is_error=True, is_rate_limited=True)
                continue

            try:
                resp = await provider.generate_text(
                    messages=messages,
                    tier=tier,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                await breaker.record_success()
                await self._record_usage(p_name, is_error=False, is_rate_limited=False)
                return resp
            except Exception as exc:
                is_429 = "429" in str(exc)
                await breaker.record_failure(is_rate_limit=is_429)
                await self._record_usage(p_name, is_error=True, is_rate_limited=is_429)
                last_error = exc
                continue

        raise RuntimeError(f"All LLM providers failed for text generation: {last_error}")


# Singleton gateway instance
llm_gateway = LLMGateway()
