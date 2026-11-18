"""Source adapter contract for company ecosystems.

Every company ecosystem (YC/Work at a Startup today, Product Hunt / YC's
main directory / a16z portfolio / … later) implements :class:`CompanySourceAdapter`
and owns its own DOM selectors, navigation, authentication requirements,
pagination, rate limits, retry policies and error classification.

Nothing outside an adapter may know selectors. Everything outside an
adapter receives normalized :class:`CompanySighting` / :class:`JobSighting`
dataclasses.

Adapters never write to the database; persistence lives in
``apps.company_intel.discovery`` / ``apps.company_intel.opportunities``
so that checkpointing and resume are testable without a browser.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable

#: Fetches ``url`` and returns the response body as text. Browser-backed
#: fetchers (see ``apps.company_intel.sources.waas_site``) and test doubles
#: both satisfy this signature.
HtmlFetcher = Callable[[str], str]


@dataclass(frozen=True)
class FounderSighting:
    """Public professional profile info for a founder. Never private data."""

    name: str | None
    linkedin_url: str | None
    bio: str | None = None
    source_record_id: str | None = None


@dataclass(frozen=True)
class JobSighting:
    """One open position observed on a source."""

    source_job_id: str
    title: str
    url: str
    company_source_record_id: str | None = None
    state: str | None = None
    location: str | None = None
    locations: tuple[str, ...] = ()
    remote: str | None = None
    employment_type: str | None = None
    visa: str | None = None
    min_experience: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    equity_min: float | None = None
    equity_max: float | None = None
    #: Raw salary/equity display text when only ranges are available
    #: (e.g. directory chips like "$160K - $240K"). Never parsed into numbers.
    salary_text: str | None = None
    equity_text: str | None = None
    skills: tuple[str, ...] = ()
    description: str | None = None
    updated_at: str | None = None
    hiring_manager_name: str | None = None


@dataclass(frozen=True)
class CompanySighting:
    """One company observed on a source. All fields best-effort/nullable."""

    source_record_id: str
    name: str
    profile_url: str
    slug: str | None = None
    batch: str | None = None
    website: str | None = None
    website_display: str | None = None
    location: str | None = None
    country: str | None = None
    team_size: int | None = None
    stage: str | None = None
    sectors: tuple[str, ...] = ()
    one_liner: str | None = None
    is_hiring: bool | None = None
    founders: tuple[FounderSighting, ...] = ()
    jobs: tuple[JobSighting, ...] = ()
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass(frozen=True)
class DirectoryPage:
    """One page of directory results.

    ``next_cursor`` is the opaque resume token for the next page; ``None``
    means "no further page is known" (either the end or an unverified
    pagination mechanism — check ``incomplete``).
    """

    companies: tuple[CompanySighting, ...]
    next_cursor: str | None = None
    incomplete: bool = False
    notes: tuple[str, ...] = ()
    pages_fetched: int = 1


class SourceError(RuntimeError):
    """Classify an adapter failure without leaking provider details."""

    def __init__(self, kind: str, message: str, *, retryable: bool = False):
        self.kind = kind
        self.retryable = retryable
        super().__init__(f"[{kind}] {message}")


class SourceAccessBlocked(SourceError):
    """The source refused access (auth wall, CAPTCHA, 403/429). Detection only.

    The operator resolves the block manually; adapters must never attempt to
    bypass it.
    """


class CompanySourceAdapter(ABC):
    """Contract implemented by every company ecosystem source."""

    #: Stable provider key, used as ``CompanySource.provider``.
    name: str = "base"
    #: Human label for admin/UI.
    title: str = "Company source"

    def __init__(self, fetch: HtmlFetcher | None = None) -> None:
        self._fetch = fetch

    # -- capabilities -------------------------------------------------

    @abstractmethod
    def source_metadata(self) -> dict[str, Any]:
        """Static metadata: base URLs, auth requirements, pagination mode."""

    def validate_source_access(self) -> bool:
        """Cheap reachability probe. False means "do not proceed"."""
        try:
            page = self.list_directory(limit=1)
            return bool(page.companies) or page.next_cursor is not None
        except SourceError:
            return False

    # -- discovery ----------------------------------------------------

    @abstractmethod
    def list_directory(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> DirectoryPage:
        """One page of the company directory."""

    @abstractmethod
    def get_company_details(self, source_record_id: str) -> CompanySighting:
        """Full company record (jobs, founders) by source id or slug."""

    @abstractmethod
    def discover_company_jobs(self, source_record_id: str) -> list[JobSighting]:
        """All publicly listed open positions for one company."""
