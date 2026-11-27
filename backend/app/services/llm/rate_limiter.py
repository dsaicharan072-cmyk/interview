import asyncio
import time
from enum import Enum
from typing import Optional


class CircuitState(str, Enum):
    CLOSED = "closed"        # Normal operation: requests pass through
    OPEN = "open"            # Failing: fast-fail, bypass provider
    HALF_OPEN = "half_open"  # Testing recovery: permit single probe request


class TokenBucket:
    """
    Asynchronous Token Bucket rate limiter.
    Ensures provider queries stay within free-tier RPM and TPM limits.
    """

    def __init__(self, capacity: float, refill_rate_per_sec: float):
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate_per_sec)
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: float = 1.0) -> bool:
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            self.last_refill = now
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)

            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    async def wait_and_acquire(self, tokens: float = 1.0, timeout: float = 5.0) -> bool:
        start = time.monotonic()
        while time.monotonic() - start < timeout:
            if await self.acquire(tokens):
                return True
            await asyncio.sleep(0.1)
        return False


class CircuitBreaker:
    """
    Three-state Circuit Breaker for LLM providers.
    Prevents hammering failing/rate-limited APIs and enables automatic recovery.
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_state_change = time.monotonic()
        self._lock = asyncio.Lock()

    async def can_execute(self) -> bool:
        async with self._lock:
            now = time.monotonic()
            if self.state == CircuitState.CLOSED:
                return True

            if self.state == CircuitState.OPEN:
                if now - self.last_state_change >= self.recovery_timeout:
                    self.state = CircuitState.HALF_OPEN
                    self.last_state_change = now
                    return True
                return False

            if self.state == CircuitState.HALF_OPEN:
                # In half-open, allow one probe request
                return True

            return False

    async def record_success(self):
        async with self._lock:
            if self.state in (CircuitState.HALF_OPEN, CircuitState.OPEN):
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.last_state_change = time.monotonic()
            elif self.failure_count > 0:
                self.failure_count = max(0, self.failure_count - 1)

    async def record_failure(self, is_rate_limit: bool = False):
        async with self._lock:
            self.failure_count += 1
            if self.failure_count >= self.failure_threshold or is_rate_limit:
                self.state = CircuitState.OPEN
                self.last_state_change = time.monotonic()
