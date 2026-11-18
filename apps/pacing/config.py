"""Centralized automation configuration.

Loads ``config/automation.yaml`` (overridable via the
``AUTOMATION_CONFIG_PATH`` environment variable) and overlays
environment variable overrides. No business logic may hardcode the
values defined here; import :func:`get_automation_config` instead.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

_DEFAULT_PATH = Path("config") / "automation.yaml"


@dataclass(frozen=True)
class DelayRange:
    min_ms: int
    max_ms: int

    def __post_init__(self) -> None:
        if self.min_ms < 0 or self.max_ms < self.min_ms:
            raise ValueError(
                f"invalid delay range: {self.min_ms}..{self.max_ms}"
            )


@dataclass(frozen=True)
class PacingConfig:
    filters: DelayRange = DelayRange(2000, 5000)
    job_detail_navigation: DelayRange = DelayRange(3000, 8000)
    application_start: DelayRange = DelayRange(15000, 30000)
    form_transition: DelayRange = DelayRange(1000, 3000)
    upload_completion: DelayRange = DelayRange(1000, 2000)
    post_submit: DelayRange = DelayRange(2000, 5000)
    connect: DelayRange = DelayRange(4000, 9000)
    profile_navigation: DelayRange = DelayRange(2000, 5000)
    people_scroll: DelayRange = DelayRange(800, 1800)


@dataclass(frozen=True)
class RetryConfig:
    max_attempts: int = 3
    base_backoff_ms: int = 30_000
    max_backoff_ms: int = 1_800_000
    jitter_ms: int = 5_000


@dataclass(frozen=True)
class CircuitBreakerConfig:
    failure_threshold: int = 3
    cooldown_ms: int = 300_000
    half_open_requests: int = 1


@dataclass(frozen=True)
class ProviderPolicy:
    """Per-provider policy: pacing, limiter, circuit breaker, autonomy."""

    name: str
    requests_per_minute: float = 6.0
    burst: int = 2
    max_concurrent_submissions: int = 1
    autonomous_submission_allowed: bool = True
    pacing_multiplier: float = 1.0
    retry: RetryConfig = field(default_factory=RetryConfig)
    circuit_breaker: CircuitBreakerConfig = field(
        default_factory=CircuitBreakerConfig
    )


@dataclass(frozen=True)
class AutomationConfig:
    max_concurrent_applications: int = 1
    application_start_interval_ms: int = 5000
    pacing: PacingConfig = field(default_factory=PacingConfig)
    retry: RetryConfig = field(default_factory=RetryConfig)
    circuit_breaker: CircuitBreakerConfig = field(
        default_factory=CircuitBreakerConfig
    )
    providers: dict[str, ProviderPolicy] = field(default_factory=dict)
    #: Free-form pass-through for domain sections owned by other subsystems
    #: (e.g. ``companyIntel``). Consumers parse their own slice, so adding a
    #: section here never changes existing behavior.
    extra: dict[str, Any] = field(default_factory=dict)

    def provider(self, name: str) -> ProviderPolicy:
        key = (name or "").strip().lower()
        if key in self.providers:
            return self.providers[key]
        for known, policy in self.providers.items():
            if known in key or key in known:
                return policy
        return ProviderPolicy(name=key or "default")


def _delay_range(raw: Any) -> DelayRange:
    if isinstance(raw, dict):
        return DelayRange(
            min_ms=int(raw.get("min_ms", raw.get("minMs", 0))),
            max_ms=int(raw.get("max_ms", raw.get("maxMs", 0))),
        )
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        return DelayRange(int(raw[0]), int(raw[1]))
    raise ValueError(f"invalid delay range config: {raw!r}")


def _retry(raw: Any) -> RetryConfig:
    if not isinstance(raw, dict):
        return RetryConfig()
    return RetryConfig(
        max_attempts=int(raw.get("maxAttempts", raw.get("max_attempts", 3))),
        base_backoff_ms=int(
            raw.get("baseBackoffMs", raw.get("base_backoff_ms", 30_000))
        ),
        max_backoff_ms=int(
            raw.get("maxBackoffMs", raw.get("max_backoff_ms", 1_800_000))
        ),
        jitter_ms=int(raw.get("jitterMs", raw.get("jitter_ms", 5_000))),
    )


def _circuit(raw: Any) -> CircuitBreakerConfig:
    if not isinstance(raw, dict):
        return CircuitBreakerConfig()
    return CircuitBreakerConfig(
        failure_threshold=int(
            raw.get("failureThreshold", raw.get("failure_threshold", 3))
        ),
        cooldown_ms=int(
            raw.get("cooldownMs", raw.get("cooldown_ms", 300_000))
        ),
        half_open_requests=int(
            raw.get("halfOpenRequests", raw.get("half_open_requests", 1))
        ),
    )


def load_automation_config(
    path: str | os.PathLike[str] | None = None,
) -> AutomationConfig:
    env_path = os.getenv("AUTOMATION_CONFIG_PATH")
    resolved = Path(path or env_path or _DEFAULT_PATH)
    raw: dict[str, Any] = {}
    if resolved.exists():
        raw = yaml.safe_load(resolved.read_text(encoding="utf-8")) or {}

    pacing_raw = raw.get("pacing", {}) or {}
    pacing = PacingConfig(
        filters=_delay_range(pacing_raw.get("filters", (2000, 5000))),
        job_detail_navigation=_delay_range(
            pacing_raw.get("jobDetails", pacing_raw.get("job_detail_navigation", (3000, 8000)))
        ),
        application_start=_delay_range(
            pacing_raw.get("applicationStart", pacing_raw.get("application_start", (15000, 30000)))
        ),
        form_transition=_delay_range(
            pacing_raw.get("formTransition", pacing_raw.get("form_transition", (1000, 3000)))
        ),
        upload_completion=_delay_range(
            pacing_raw.get("uploadCompletion", pacing_raw.get("upload_completion", (1000, 2000)))
        ),
        post_submit=_delay_range(
            pacing_raw.get("postSubmit", pacing_raw.get("post_submit", (2000, 5000)))
        ),
        connect=_delay_range(
            pacing_raw.get("connect", (4000, 9000))
        ),
        profile_navigation=_delay_range(
            pacing_raw.get("profileNavigation", pacing_raw.get("profile_navigation", (2000, 5000)))
        ),
        people_scroll=_delay_range(
            pacing_raw.get("peopleScroll", pacing_raw.get("people_scroll", (800, 1800)))
        ),
    )

    providers: dict[str, ProviderPolicy] = {}
    providers_raw = raw.get("providers", {}) or {}
    if isinstance(providers_raw, dict):
        for name, spec in providers_raw.items():
            spec = spec or {}
            providers[name.lower()] = ProviderPolicy(
                name=name,
                requests_per_minute=float(
                    spec.get("requestsPerMinute", 6.0)
                ),
                burst=int(spec.get("burst", 2)),
                max_concurrent_submissions=int(
                    spec.get("maxConcurrentSubmissions", 1)
                ),
                autonomous_submission_allowed=bool(
                    spec.get("autonomousSubmissionAllowed", True)
                ),
                pacing_multiplier=float(spec.get("pacingMultiplier", 1.0)),
                retry=_retry(spec.get("retry")),
                circuit_breaker=_circuit(spec.get("circuitBreaker")),
            )

    automation_raw = raw.get("automation", {}) or {}
    queue_raw = raw.get("application_queue", {}) or {}
    return AutomationConfig(
        max_concurrent_applications=int(
            automation_raw.get("maxConcurrentApplications", 1)
        ),
        application_start_interval_ms=int(
            queue_raw.get("min_start_interval_ms", 5000)
        ),
        pacing=pacing,
        retry=_retry(raw.get("retry")),
        circuit_breaker=_circuit(raw.get("circuitBreaker")),
        providers=providers,
        extra={
            key: value
            for key, value in raw.items()
            if key not in {"automation", "application_queue", "pacing", "retry", "circuitBreaker", "providers"}
        },
    )


_cache: AutomationConfig | None = None


def get_automation_config(refresh: bool = False) -> AutomationConfig:
    global _cache
    if _cache is None or refresh:
        _cache = load_automation_config()
    return _cache


def override_automation_config(config: AutomationConfig) -> None:
    """Test hook: replace the cached configuration."""
    global _cache
    _cache = config
