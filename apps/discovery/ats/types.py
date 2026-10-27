"""Shared types for the ATS discovery layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ATSCompany:
    """Which ATS a company uses. Mirrors the future ``ATSCompany`` model."""

    name: str
    ats_provider: str
    ats_identifier: str
    careers_url: str = ""
    enabled: bool = True


@dataclass
class ATSMetrics:
    """Per-run counters for one provider (or a whole discovery run)."""

    provider: str = ""
    companies_processed: int = 0
    companies_failed: int = 0
    jobs_found: int = 0
    jobs_inserted: int = 0
    jobs_updated: int = 0
    jobs_deduplicated: int = 0
    jobs_rejected: int = 0
    request_count: int = 0
    request_failures: int = 0
    rate_limit_count: int = 0
    retry_count: int = 0
    total_request_ms: float = 0.0

    @property
    def average_request_ms(self) -> float:
        if not self.request_count:
            return 0.0
        return self.total_request_ms / self.request_count

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "companies_processed": self.companies_processed,
            "companies_failed": self.companies_failed,
            "jobs_found": self.jobs_found,
            "jobs_inserted": self.jobs_inserted,
            "jobs_updated": self.jobs_updated,
            "jobs_deduplicated": self.jobs_deduplicated,
            "jobs_rejected": self.jobs_rejected,
            "request_count": self.request_count,
            "request_failures": self.request_failures,
            "rate_limit_count": self.rate_limit_count,
            "retry_count": self.retry_count,
            "average_request_ms": round(self.average_request_ms, 1),
        }


class ATSError(RuntimeError):
    """Base class for provider-specific failures."""

    def __init__(
        self,
        provider: str,
        message: str,
        *,
        retryable: bool = False,
        status_code: int | None = None,
        retry_after: str | float | None = None,
    ) -> None:
        super().__init__(f"[{provider}] {message}")
        self.provider = provider
        self.retryable = retryable
        self.status_code = status_code
        self.retry_after = retry_after


class ATSConfigurationError(ATSError):
    """Invalid board/company identifier (HTTP 404, bad payload shape)."""

    def __init__(self, provider: str, message: str, **kwargs: Any) -> None:
        super().__init__(provider, message, retryable=False, **kwargs)


class ATSAuthorizationError(ATSError):
    """The provider/source is not authorized to be queried at all.

    Distinct from :class:`ATSConfigurationError` (wrong board token) and
    from transient failures (timeout / 5xx / 429): no retry, wait or
    configuration change can make an unauthorized interface available.
    The engine classifies it as ``ErrorClass.PROVIDER_RESTRICTION``
    (fatal): one attempt, immediate ``failing`` health, no retry loop.
    """

    def __init__(self, provider: str, message: str, **kwargs: Any) -> None:
        super().__init__(provider, message, retryable=False, **kwargs)


class ATSTransientError(ATSError):
    """Timeout / connection / HTTP 5xx / HTTP 429. Safe to retry."""

    def __init__(self, provider: str, message: str, **kwargs: Any) -> None:
        super().__init__(provider, message, retryable=True, **kwargs)


class ATSRateLimited(ATSTransientError):
    """HTTP 429. Caller should honor ``retry_after`` before retrying."""


@dataclass
class ATSFetchResult:
    jobs: list[dict[str, Any]] = field(default_factory=list)
    raw_payload_size: int = 0
