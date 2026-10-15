"""Per-provider circuit breaker.

CLOSED -> OPEN after ``failure_threshold`` consecutive failures.
OPEN -> HALF_OPEN after ``cooldown_ms``.
HALF_OPEN -> CLOSED on success, -> OPEN on failure.
"""

from __future__ import annotations

import threading
import time
from enum import Enum
from typing import Callable

from apps.pacing.config import CircuitBreakerConfig


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(RuntimeError):
    def __init__(self, name: str, retry_after_ms: int) -> None:
        self.name = name
        self.retry_after_ms = retry_after_ms
        super().__init__(
            f"Circuit '{name}' is open; retry after {retry_after_ms}ms"
        )


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        config: CircuitBreakerConfig | None = None,
        *,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self._now = now
        self._state = CircuitState.CLOSED
        self._failures = 0
        self._opened_at: float = 0.0
        self._half_open_in_flight = 0
        self._lock = threading.Lock()

    @property
    def state(self) -> CircuitState:
        with self._lock:
            self._maybe_half_open()
            return self._state

    def _maybe_half_open(self) -> None:
        if self._state is CircuitState.OPEN:
            elapsed = (self._now() - self._opened_at) * 1000
            if elapsed >= self.config.cooldown_ms:
                self._state = CircuitState.HALF_OPEN
                self._half_open_in_flight = 0

    def allow_request(self) -> bool:
        with self._lock:
            self._maybe_half_open()
            if self._state is CircuitState.CLOSED:
                return True
            if self._state is CircuitState.OPEN:
                return False
            # HALF_OPEN: allow limited probe requests
            if self._half_open_in_flight < self.config.half_open_requests:
                self._half_open_in_flight += 1
                return True
            return False

    def check(self) -> None:
        if not self.allow_request():
            retry_ms = max(
                0,
                int(
                    self.config.cooldown_ms
                    - (self._now() - self._opened_at) * 1000
                ),
            )
            raise CircuitOpenError(self.name, retry_ms)

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._state = CircuitState.CLOSED
            self._half_open_in_flight = 0

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._state is CircuitState.HALF_OPEN:
                self._open()
            elif self._failures >= self.config.failure_threshold:
                self._open()

    def _open(self) -> None:
        self._state = CircuitState.OPEN
        self._opened_at = self._now()
        self._half_open_in_flight = 0

    def reset(self) -> None:
        with self._lock:
            self._state = CircuitState.CLOSED
            self._failures = 0
            self._half_open_in_flight = 0


_registry: dict[str, CircuitBreaker] = {}
_registry_lock = threading.Lock()


def get_circuit_breaker(
    name: str,
    config: CircuitBreakerConfig | None = None,
) -> CircuitBreaker:
    with _registry_lock:
        if name not in _registry:
            _registry[name] = CircuitBreaker(name, config)
        return _registry[name]
