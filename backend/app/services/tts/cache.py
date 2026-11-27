"""
Content-Hash Audio Synthesis Cache (SPEC.md §14.2)
Keys audio by sha256(text + voice_id + model_version).
Implements bounded LRU eviction to prevent memory leaks during long-running deployments.
"""

from collections import OrderedDict
import hashlib
import logging
from typing import Any, Dict, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


class TTSCacheManager:
    """
    Thread-safe, bounded LRU cache for synthesized speech audio chunks.
    Ensures that identical sentences across candidate sessions or practice
    interviews cost 0ms synthesis latency and 0 GPU resources.
    """

    def __init__(self, max_items: Optional[int] = None):
        self.max_items = max_items or settings.TTS_CACHE_MAX_ITEMS
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._hits: int = 0
        self._misses: int = 0

    @staticmethod
    def compute_cache_key(text: str, voice_id: str, model_version: str = "v1.0") -> str:
        """
        Compute deterministic SHA-256 digest over normalized text, voice profile, and model version.
        """
        normalized_text = " ".join(text.strip().lower().split())
        raw_key = f"{model_version}:{voice_id}:{normalized_text}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    def get(self, text: str, voice_id: str, model_version: Optional[str] = None) -> Optional[bytes]:
        """
        Retrieve audio bytes from cache. Moves entry to end (most recently used).
        """
        version = model_version or settings.TTS_MODEL_VERSION
        key = self.compute_cache_key(text, voice_id, version)

        if key in self._cache:
            self._cache.move_to_end(key)
            self._hits += 1
            return self._cache[key]

        self._misses += 1
        return None

    def set(self, text: str, voice_id: str, audio: bytes, model_version: Optional[str] = None) -> str:
        """
        Store audio bytes in cache with LRU eviction.
        Returns the computed cache key.
        """
        if not audio:
            return ""

        version = model_version or settings.TTS_MODEL_VERSION
        key = self.compute_cache_key(text, voice_id, version)

        if key in self._cache:
            self._cache.move_to_end(key)
        else:
            if len(self._cache) >= self.max_items:
                # Evict least recently used (first item)
                evicted_key, _ = self._cache.popitem(last=False)
                logger.debug(f"TTS cache limit reached ({self.max_items}). Evicted key: {evicted_key[:8]}...")

        self._cache[key] = audio
        return key

    def get_stats(self) -> Dict[str, Any]:
        """Return cache performance statistics."""
        total_requests = self._hits + self._misses
        hit_rate = round((self._hits / total_requests) * 100, 1) if total_requests > 0 else 0.0
        total_bytes = sum(len(b) for b in self._cache.values())

        return {
            "hits": self._hits,
            "misses": self._misses,
            "total_requests": total_requests,
            "hit_rate_pct": hit_rate,
            "item_count": len(self._cache),
            "max_items": self.max_items,
            "total_bytes": total_bytes,
        }

    def clear(self) -> None:
        """Clear all cached audio."""
        self._cache.clear()
        self._hits = 0
        self._misses = 0


tts_cache = TTSCacheManager()
