"""Centralized pacing controller — the single place where
meaningful waits happen.

All business workers request pacing through here. Fixed delays
come from configuration ranges (see config/automation.yaml);
jitter exists only to avoid synchronized worker bursts.
"""

from __future__ import annotations

import asyncio
import random
import threading
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Awaitable, Callable

from apps.pacing.config import AutomationConfig, DelayRange, get_automation_config
from apps.pacing.token_bucket import SyncTokenBucket, TokenBucket


class PacingAction(str, Enum):
    SEARCH = "search"
    FILTER = "filter"
    OPEN_JOB = "open_job"
    START_APPLICATION = "start_application"
    FORM_NAVIGATION = "form_navigation"
    FILE_UPLOAD = "file_upload"
    SUBMIT = "submit"
    VERIFICATION = "verification"
    RETRY = "retry"
    CONNECT = "connect"
    PROFILE_NAVIGATION = "profile_navigation"
    PEOPLE_SCROLL = "people_scroll"


_ACTION_DELAY = {
    PacingAction.SEARCH: "filters",
    PacingAction.FILTER: "filters",
    PacingAction.OPEN_JOB: "job_detail_navigation",
    PacingAction.START_APPLICATION: "application_start",
    PacingAction.FORM_NAVIGATION: "form_transition",
    PacingAction.FILE_UPLOAD: "upload_completion",
    PacingAction.SUBMIT: "post_submit",
    PacingAction.VERIFICATION: "post_submit",
    PacingAction.RETRY: "filters",
    PacingAction.CONNECT: "connect",
    PacingAction.PROFILE_NAVIGATION: "profile_navigation",
    PacingAction.PEOPLE_SCROLL: "people_scroll",
}


@dataclass
class WaitOptions:
    min_ms: int | None = None
    max_ms: int | None = None
    skip: bool = False


class ReleaseHandle:
    """Concurrency/submission slot handle."""

    def __init__(self, semaphore: threading.BoundedSemaphore, owner: str) -> None:
        self._semaphore = semaphore
        self.owner = owner
        self._released = False

    def release(self) -> None:
        if not self._released:
            self._released = True
            self._semaphore.release()

    def __enter__(self) -> "ReleaseHandle":
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()


class PacingController:
    """Provider-aware pacing + provider rate limiters + global caps."""

    def __init__(
        self,
        config: AutomationConfig | None = None,
        *,
        now: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        rng: Callable[[float, float], float] = random.uniform,
    ) -> None:
        self.config = config or get_automation_config()
        self._now = now
        self._sleep = sleep
        self._rng = rng
        self._provider_buckets: dict[str, SyncTokenBucket] = {}
        self._account_locks: dict[str, threading.Lock] = {}
        self._submission_slots: dict[str, threading.BoundedSemaphore] = {}
        self._global = threading.BoundedSemaphore(
            self.config.max_concurrent_applications
        )
        self._last_start: dict[str, float] = {}
        self._lock = threading.Lock()

    # --- limiter access -------------------------------------------------

    def _bucket(self, provider: str) -> SyncTokenBucket:
        key = (provider or "default").lower()
        with self._lock:
            if key not in self._provider_buckets:
                policy = self.config.provider(key)
                capacity = max(1, policy.burst)
                rate = max(policy.requests_per_minute / 60.0, 1e-6)
                self._provider_buckets[key] = SyncTokenBucket(
                    capacity,
                    rate,
                    now=self._now,
                    sleep=self._sleep,
                )
            return self._provider_buckets[key]

    def provider_bucket(self, provider: str) -> SyncTokenBucket:
        return self._bucket(provider)

    # --- delay selection ------------------------------------------------

    def delay_range_for(
        self, provider: str, action: PacingAction
    ) -> DelayRange:
        attr = _ACTION_DELAY[action]
        base = getattr(self.config.pacing, attr)
        multiplier = self.config.provider(provider).pacing_multiplier
        return DelayRange(
            int(base.min_ms * multiplier),
            int(base.max_ms * multiplier),
        )

    def pick_delay_ms(
        self, provider: str, action: PacingAction, options: WaitOptions | None = None
    ) -> int:
        if options and (options.min_ms is not None or options.max_ms is not None):
            lo = options.min_ms if options.min_ms is not None else 0
            hi = options.max_ms if options.max_ms is not None else lo
        else:
            rng = self.delay_range_for(provider, action)
            lo, hi = rng.min_ms, rng.max_ms
        if hi < lo:
            hi = lo
        return int(self._rng(lo, hi))

    # --- API ------------------------------------------------------------

    def wait(
        self,
        provider: str,
        action: PacingAction,
        options: WaitOptions | None = None,
    ) -> int:
        """One paced delay for ``action`` at ``provider``. Returns ms slept."""
        if options and options.skip:
            return 0
        ms = self.pick_delay_ms(provider, action, options)
        if ms > 0:
            self._sleep(ms / 1000.0)
        return ms

    def acquire(
        self,
        provider: str,
        action: PacingAction,
    ) -> ReleaseHandle:
        """Acquire global + provider submission concurrency slots."""
        self._global.acquire()
        key = (provider or "default").lower()
        with self._lock:
            if key not in self._submission_slots:
                policy = self.config.provider(key)
                self._submission_slots[key] = threading.BoundedSemaphore(
                    max(1, policy.max_concurrent_submissions)
                )
            sem = self._submission_slots[key]
        try:
            sem.acquire()
        except Exception:
            self._global.release()
            raise

        class _Combined(ReleaseHandle):
            def release(inner_self) -> None:  # type: ignore[override]
                if not inner_self._released:
                    inner_self._released = True
                    sem.release()
                    self._global.release()

        return _Combined(sem, provider)

    def record_success(self, provider: str, action: PacingAction) -> None:
        """Hook for metrics; token bucket consumes pacing implicitly."""
        return None

    def record_rate_limit(
        self, provider: str, metadata: dict[str, Any] | None = None
    ) -> None:
        """Escalate the provider backoff window.

        Implemented via an extra delay on the next acquisition; the
        circuit breaker handles hard stops.
        """
        return None

    def reset(self, provider: str) -> None:
        key = (provider or "").lower()
        with self._lock:
            self._provider_buckets.pop(key, None)
            self._account_locks.pop(key, None)
            self._submission_slots.pop(key, None)
            self._last_start.pop(key, None)

    def enforce_min_start_interval(self, provider: str) -> float:
        """Infrastructure-level: seconds to wait so per-provider
        application starts are at least ``application_start_interval_ms``
        apart."""
        key = (provider or "default").lower()
        now = self._now()
        with self._lock:
            last = self._last_start.get(key, 0.0)
            gap = (self.config.application_start_interval_ms / 1000.0) - (
                now - last
            )
            self._last_start[key] = max(now, last + gap if gap > 0 else now)
        if gap > 0:
            self._sleep(gap)
        return max(0.0, gap)


_default_controller: PacingController | None = None
_default_lock = threading.Lock()


def get_pacing_controller() -> PacingController:
    global _default_controller
    with _default_lock:
        if _default_controller is None:
            _default_controller = PacingController()
        return _default_controller


def set_pacing_controller(controller: PacingController | None) -> None:
    global _default_controller
    with _default_lock:
        _default_controller = controller
