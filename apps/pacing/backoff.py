"""Exponential backoff with Retry-After precedence.

Provider signals outrank local defaults:

    provider Retry-After  >  provider config  >  local exponential default

Jitter is used only to avoid synchronized worker bursts, not to
evade provider protections.
"""

from __future__ import annotations

import random
import time
from email.utils import parsedate_to_datetime
from typing import Callable

from apps.pacing.config import RetryConfig


def compute_backoff_ms(
    attempt: int,
    config: RetryConfig | None = None,
    *,
    retry_after: str | float | None = None,
    now: float | None = None,
    rand: Callable[[float], float] = random.uniform,
) -> int:
    """Delay before the next attempt, in milliseconds."""
    config = config or RetryConfig()
    if retry_after is not None:
        parsed = parse_retry_after(retry_after, now=now)
        if parsed is not None:
            return int(parsed * 1000)
    exponential = min(
        config.max_backoff_ms,
        config.base_backoff_ms * (2**attempt),
    )
    jitter = rand(0, config.jitter_ms)
    return int(exponential + jitter)


def parse_retry_after(
    value: str | float | int | None,
    *,
    now: float | None = None,
) -> float | None:
    """Parse a Retry-After header value (seconds or HTTP-date)."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return max(0.0, float(value))
    text = value.strip()
    if not text:
        return None
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        target = parsedate_to_datetime(text)
        if target.tzinfo is None:
            from datetime import timezone

            target = target.replace(tzinfo=timezone.utc)
        reference = now if now is not None else time.time()
        return max(0.0, target.timestamp() - reference)
    except (TypeError, ValueError, OverflowError):
        return None


def backoff_seconds_for_attempt(
    attempt: int,
    config: RetryConfig | None = None,
    *,
    retry_after: str | float | None = None,
) -> float:
    return compute_backoff_ms(attempt, config, retry_after=retry_after) / 1000.0
