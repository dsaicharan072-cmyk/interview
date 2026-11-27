from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMTier(str, Enum):
    FAST = "fast"
    STRONG = "strong"


class LLMMessage(BaseModel):
    role: str  # 'system' | 'user' | 'assistant'
    content: str


class LLMUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMResponse(BaseModel):
    content: str
    model: str
    provider: str
    usage: Optional[LLMUsage] = None
    finish_reason: Optional[str] = None


class LLMProvider(ABC):
    """Abstract Base Class for LLM Providers (Gemini, Groq, OpenRouter, Mock)."""

    name: str

    @abstractmethod
    async def generate_text(
        self,
        messages: List[LLMMessage],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """Generate unstructured or formatted text response."""
        pass

    @abstractmethod
    async def generate_json(
        self,
        messages: List[LLMMessage],
        schema: Type[T],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> T:
        """Generate structured response adhering strictly to a Pydantic schema."""
        pass
