"""ATS provider abstraction + registry.

Providers fetch published jobs over plain HTTP and normalize them into
the EXISTING :class:`apps.discovery.providers.base.NormalizedJob` model —
no second job schema. The discovery worker depends on this interface,
never on concrete providers, so adding ``workday``/``workable`` later is
just: implement, test, register.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Callable

import requests

from apps.discovery.ats.http import DEFAULT_TIMEOUT_S, ats_session
from apps.discovery.providers.base import NormalizedJob
from apps.pacing.backoff import compute_backoff_ms, parse_retry_after
from apps.pacing.circuit_breaker import get_circuit_breaker
from apps.pacing.config import get_automation_config
from apps.pacing.controller import get_pacing_controller
from apps.discovery.ats.types import ATSConfigurationError, ATSTransientError

logger = logging.getLogger(__name__)


class ATSProvider(ABC):
    """One ATS platform (greenhouse / lever / ashby / ...)."""

    name: str = "base"
    #: What the normalized output can supply (post-hoc filterable by the
    #: discovery engine). Vocabulary: ``keyword_search``,
    #: ``location_filter``, ``remote_filter``, ``employment_type_filter``,
    #: ``department_filter``, ``compensation``, ``published_at``,
    #: ``application_url``. Providers never claim server-side search they
    #: do not have — all three current ATS APIs are bulk-listing
    #: interfaces filtered client-side by the engine.
    capabilities: frozenset[str] = frozenset()

    def __init__(
        self,
        session: requests.Session | None = None,
        *,
        timeout_s: int = DEFAULT_TIMEOUT_S,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self._session = session or ats_session()
        self._timeout_s = timeout_s
        self._sleep = sleep
        self._metrics: dict[str, int] = {
            "request_count": 0,
            "request_failures": 0,
            "rate_limit_count": 0,
            "retry_count": 0,
        }

    # -- public ------------------------------------------------------

    @abstractmethod
    def discover_jobs(
        self, company: str, identifier: str
    ) -> list[NormalizedJob]:
        """Fetch + normalize all published jobs for one board identifier.

        Must never raise for a single malformed posting — skip it and
        keep going. May raise :class:`ATSError` for board-level failures
        (invalid identifier, transport, rate limit exhaustion).
        """

    @abstractmethod
    def normalize_posting(
        self, posting: dict, *, company: str, identifier: str
    ) -> NormalizedJob | None:
        """Convert one raw posting dict. Return None to skip it."""

    # -- pacing helpers (shared; reuse existing infra) ---------------

    def _provider_policy(self):  # type: ignore[no-untyped-def]
        return get_automation_config().provider(self.name)

    def _wait_for_slot(self) -> None:
        """Per-provider token-bucket pacing (no global request limit)."""
        try:
            get_pacing_controller().provider_bucket(self.name).acquire()
        except Exception as exc:  # pacing must never break discovery
            logger.debug("[ats:%s] pacing bucket skipped: %s", self.name, exc)

    def _check_circuit(self) -> None:
        try:
            get_circuit_breaker(self.name).check()
        except Exception:
            raise

    def _record_success(self) -> None:
        try:
            get_circuit_breaker(self.name).record_success()
        except Exception:
            pass

    def _record_failure(self) -> None:
        try:
            get_circuit_breaker(self.name).record_failure()
        except Exception:
            pass

    def _sleep_s(self, seconds: float) -> None:
        if seconds <= 0:
            return
        if self._sleep is not None:
            self._sleep(seconds)
            return
        import time

        time.sleep(seconds)

    def _backoff_s(
        self, attempt: int, retry_after: str | float | None
    ) -> float:
        policy = self._provider_policy()
        retry_cfg = getattr(policy, "retry", None)
        ms = compute_backoff_ms(
            attempt, retry_cfg, retry_after=retry_after
        )
        return ms / 1000.0

    def fetch_with_retry(self, fn: Callable[[], object], *, attempts: int | None = None) -> object:  # type: ignore[type-arg]
        """Run ``fn`` with provider retry policy.

        Honors Retry-After on 429; only :class:`ATSTransientError` is
        retried. Non-retryable errors (bad identifier) raise immediately.
        """
        max_attempts = attempts or max(
            1, int(getattr(self._provider_policy().retry, "max_attempts", 3))
        )
        last: Exception | None = None
        for attempt in range(max_attempts):
            self._check_circuit()
            self._wait_for_slot()
            self._metrics["request_count"] += 1
            try:
                result = fn()
            except ATSTransientError as exc:
                last = exc
                self._metrics["request_failures"] += 1
                self._record_failure()
                is_429 = getattr(exc, "status_code", None) == 429
                if is_429:
                    self._metrics["rate_limit_count"] += 1
                if attempt + 1 >= max_attempts:
                    break
                self._metrics["retry_count"] += 1
                delay = self._backoff_s(attempt, exc.retry_after)
                # Cap sleeps in tests via injected sleep; production
                # honors the provider signal (Retry-After precedence).
                logger.warning(
                    "[ats:%s] transient failure (attempt %d/%d), "
                    "retrying in %.1fs: %s",
                    self.name,
                    attempt + 1,
                    max_attempts,
                    delay,
                    exc,
                )
                self._sleep_s(delay)
                continue
            except ATSConfigurationError:
                # Invalid board identifier: caller error, not an
                # outage. Never retry, never trip the circuit breaker.
                self._metrics["request_failures"] += 1
                raise
            except Exception:
                self._metrics["request_failures"] += 1
                self._record_failure()
                raise
            self._record_success()
            return result
        assert last is not None
        raise last

    @property
    def metrics_snapshot(self) -> dict[str, int]:
        return dict(self._metrics)


class ATSProviderRegistry:
    """Name -> provider factory. No if/elif chains at call sites."""

    def __init__(self) -> None:
        self._factories: dict[str, Callable[[], ATSProvider]] = {}

    def register(
        self, name: str, factory: Callable[[], ATSProvider]
    ) -> None:
        key = (name or "").strip().lower()
        if not key:
            raise ValueError("provider name must be non-empty")
        self._factories[key] = factory

    def provider(self, name: str, **kwargs: object) -> ATSProvider:  # type: ignore[type-arg]
        """Alias for :meth:`get` (matches the requested ``registry.get``)."""
        return self.get(name, **kwargs)

    def get(self, name: str, **kwargs: object) -> ATSProvider:  # type: ignore[type-arg]
        key = (name or "").strip().lower()
        try:
            factory = self._factories[key]
        except KeyError as exc:
            raise KeyError(
                f"Unknown ATS provider {name!r}. "
                f"Available: {sorted(self._factories)}"
            ) from exc
        provider = factory()
        # Allow per-call overrides (e.g. tests injecting a session).
        for attr, value in kwargs.items():
            setattr(provider, attr, value)
        return provider

    @property
    def names(self) -> list[str]:
        return sorted(self._factories)


_registry = ATSProviderRegistry()


def get_ats_registry() -> ATSProviderRegistry:
    return _registry


def register_ats_provider(name: str):  # type: ignore[no-untyped-def]
    """Decorator: ``@register_ats_provider("greenhouse")``."""

    def _wrap(cls):  # type: ignore[no-untyped-def]
        _registry.register(name, cls)
        return cls

    return _wrap


def _parse_retry_after_seconds(value: object) -> float | None:
    if value is None:
        return None
    try:
        return parse_retry_after(value)  # type: ignore[arg-type]
    except Exception:
        return None


__all__ = [
    "ATSProvider",
    "ATSProviderRegistry",
    "get_ats_registry",
    "register_ats_provider",
]
