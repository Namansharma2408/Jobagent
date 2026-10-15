"""Token bucket rate limiter.

Limits are configuration-driven; nothing here assumes a provider
threshold. The bucket smooths worker bursts — it is not an evasion
mechanism.
"""

from __future__ import annotations

import asyncio
import threading
import time
from typing import Any, Awaitable, Callable


class TokenBucket:
    """Classic token bucket with async acquisition."""

    def __init__(
        self,
        capacity: int,
        refill_rate_per_second: float,
        *,
        now: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[Any] | None] | None = None,
    ) -> None:
        if capacity <= 0 or refill_rate_per_second <= 0:
            raise ValueError("capacity and refill rate must be positive")
        self.capacity = capacity
        self.refill_rate = refill_rate_per_second
        self._tokens = float(capacity)
        self._last = now()
        self._now = now
        self._sleep = sleep
        self._lock = asyncio.Lock()

    def _refill(self) -> None:
        now = self._now()
        elapsed = max(0.0, now - self._last)
        self._tokens = min(
            float(self.capacity),
            self._tokens + elapsed * self.refill_rate,
        )
        self._last = now

    async def _async_sleep(self, seconds: float) -> None:
        if self._sleep is not None:
            result = self._sleep(seconds)
            if asyncio.iscoroutine(result) or isinstance(
                result, asyncio.Future
            ):
                await result
            return
        await asyncio.sleep(seconds)

    async def acquire(self, tokens: float = 1.0) -> float:
        """Wait until ``tokens`` are available; returns waited seconds."""
        waited = 0.0
        while True:
            await self._lock.acquire()
            try:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return waited
                delay = (tokens - self._tokens) / self.refill_rate
            finally:
                self._lock.release()
            waited += delay
            await self._async_sleep(delay)

    def try_acquire(self, tokens: float = 1.0) -> bool:
        self._refill()
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False


class SyncTokenBucket:
    """Thread-safe synchronous variant for the non-async workers."""

    def __init__(
        self,
        capacity: int,
        refill_rate_per_second: float,
        *,
        now: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if capacity <= 0 or refill_rate_per_second <= 0:
            raise ValueError("capacity and refill rate must be positive")
        self.capacity = capacity
        self.refill_rate = refill_rate_per_second
        self._tokens = float(capacity)
        self._last = now()
        self._now = now
        self._sleep = sleep
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = self._now()
        elapsed = max(0.0, now - self._last)
        self._tokens = min(
            float(self.capacity),
            self._tokens + elapsed * self.refill_rate,
        )
        self._last = now

    def acquire(self, tokens: float = 1.0) -> float:
        waited = 0.0
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return waited
                delay = (tokens - self._tokens) / self.refill_rate
            waited += delay
            self._sleep(delay)

    def try_acquire(self, tokens: float = 1.0) -> bool:
        with self._lock:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False
