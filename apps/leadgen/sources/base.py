"""Pluggable data-source adapters for contact discovery.

The adapter contract is deliberately small:

* an adapter declares its **capabilities** (does it authorize bulk
  extraction? does it support pagination? does it need a credential?);
* an adapter yields :class:`RawContactRecord` objects and never writes to
  the database;
* an adapter that is not authorized for automated collection refuses to
  run and points at the manual import workflow.

Compliance rules enforced here:

* no *unauthorized* scraping: a source must be permitted (robots
  directives, terms, an explicit licence) before it is contacted, and a
  source that refuses automated access is reported as *blocked* instead
  of being worked around;
* credentials are read from the environment only and are never logged;
* a source that does not authorize bulk extraction cannot be executed
  automatically - :class:`SourceRestrictedError` is raised.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Iterator
from urllib.parse import urlparse


class SourceError(Exception):
    """Base class for source failures."""


class SourceRestrictedError(SourceError):
    """The source does not authorize the requested collection mode."""


class SourceBlockedError(SourceRestrictedError):
    """The source refused automated access.

    This is different from a *misconfiguration*: the source is reachable
    and permitted in principle, but it refuses this client (a bot
    protection page, an explicit access restriction, a robots directive
    that forbids the path).  The condition is **permanent** for the run:
    it is never retried, and no identity, proxy or account is rotated to
    get around it.  The caller reports the source as *blocked*.

    The exception carries the *observed facts* of the refusal - the
    hostname, the HTTP status and the failure category - so the report
    can state exactly what the source answered instead of a vague
    "it did not work".
    """

    def __init__(
        self,
        message: str,
        *,
        host: str = "",
        status: int = 0,
        category: str = "access_restriction",
    ):
        super().__init__(message)
        self.host = host
        self.status = status
        self.category = category

    @property
    def facts(self) -> dict:
        """The observed facts of the refusal (never a secret)."""
        return {
            "host": self.host,
            "status": self.status,
            "category": self.category,
            "reason": str(self),
        }


class SourceAccessDeniedError(SourceError):
    """The source answered with a *soft* refusal (an access-protection page).

    A protection page is not the same as a closed door: the source
    answered, but it asked this client to slow down.  The condition is
    **transient** - it is retried with a bounded backoff, exactly like a
    ``429`` - and it is never worked around: no user-agent is spoofed, no
    proxy or identity is rotated, no challenge is solved.

    When the refusals persist the caller escalates to
    :class:`SourceBlockedError` and reports the source as blocked.
    """

    def __init__(
        self,
        message: str,
        *,
        host: str = "",
        status: int = 0,
        category: str = "access_protection",
        retry_after: float | None = None,
    ):
        super().__init__(message)
        self.host = host
        self.status = status
        self.category = category
        self.retry_after = retry_after

    @property
    def facts(self) -> dict:
        return {
            "host": self.host,
            "status": self.status,
            "category": self.category,
            "reason": str(self),
        }


class UnauthorizedAccessError(SourceError):
    """The source refused the request (401/403) or a credential is missing."""


class RateLimitedError(SourceError):
    """The source asked us to slow down (429)."""

    def __init__(self, message: str = "rate limited", retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class SourceProtocolError(SourceError):
    """The source answered, but not in the documented format.

    This is deliberately **not** retried: a response that does not match
    the documented contract is a configuration or contract problem, and
    retrying it would only burn quota.  It is raised instead of
    returning an empty result so that a misconfigured source can never
    look like a successful run with zero records.
    """


@dataclass(frozen=True)
class SourceCapabilities:
    """What a source authorizes."""

    #: The source documents that automated/bulk extraction is allowed.
    bulk_extraction_allowed: bool = False
    #: The source is used through a manual export/import workflow.
    manual_import_required: bool = True
    #: The source supports pagination / incremental extraction.
    supports_pagination: bool = False
    #: The source needs a credential (from the environment).
    requires_credentials: bool = False
    #: Native filters the source understands.
    supports_native_filters: bool = False
    notes: str = ""


@dataclass
class RawContactRecord:
    """A record as returned by a source, before validation."""

    source_name: str
    source_record_id: str
    full_name: str = ""
    current_job_title: str = ""
    profile_url: str = ""
    #: True when the source masked part of the name (e.g. "Do***e").
    name_obfuscated: bool = False
    #: True when the record may be stored even without a name.  A
    #: profile URL without a verifiable name is a *candidate*: it is kept
    #: (with an empty name) and queued for review instead of being
    #: dropped, because the URL itself is a real, usable fact.
    allow_missing_name: bool = False
    current_company_name: str = ""
    company_website: str = ""
    company_linkedin_url: str = ""
    location: str = ""
    country: str = ""
    region: str = ""
    city: str = ""
    #: Headquarters country of the employer - kept separate from the
    #: contact's own location.
    company_country: str = ""
    company_region: str = ""
    #: Parent organisation of a subsidiary or brand, when the source
    #: states it explicitly.
    parent_company_name: str = ""
    industry: str = ""
    employee_count_exact: int | None = None
    employee_count_min: int | None = None
    employee_count_max: int | None = None
    employee_count_source: str = ""
    active_job_postings_url: str = ""
    relevant_job_families: list[str] = field(default_factory=list)
    public_professional_contact_channel: str = ""
    hiring_evidence: dict = field(default_factory=dict)
    permission_basis: str = "unspecified"
    source_url: str = ""
    observed_at: datetime | None = None
    raw: dict = field(default_factory=dict)

    @property
    def payload_hash(self) -> str:
        payload = {
            "name": self.full_name,
            "title": self.current_job_title,
            "company": self.current_company_name,
            "profile_url": self.profile_url,
        }
        return hashlib.sha256(
            "␟".join(f"{k}={v}" for k, v in sorted(payload.items())).encode("utf-8")
        ).hexdigest()


@dataclass
class RawCompanyRecord:
    """An employer as returned by a source, before validation."""

    source_name: str
    source_record_id: str
    name: str = ""
    website: str = ""
    domain: str = ""
    linkedin_url: str = ""
    industry: str = ""
    employee_count_exact: int | None = None
    employee_count_min: int | None = None
    employee_count_max: int | None = None
    employee_count_source: str = ""
    country: str = ""
    region: str = ""
    city: str = ""
    parent_company_name: str = ""
    active_job_postings_url: str = ""
    permission_basis: str = "unspecified"
    source_url: str = ""
    observed_at: datetime | None = None
    raw: dict = field(default_factory=dict)


@dataclass
class FetchResult:
    """Result of one adapter execution."""

    records: list[RawContactRecord] = field(default_factory=list)
    company_records: list[RawCompanyRecord] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    rate_limited: bool = False
    checkpoint: dict = field(default_factory=dict)
    pages_fetched: int = 0
    #: True when the source has nothing left for this query (the walk is
    #: finished).  The acquisition loop stops instead of asking for a
    #: page that does not exist.
    done: bool = False

    @property
    def returned(self) -> int:
        return len(self.records)


@dataclass
class RetryPolicy:
    """Bounded retries with exponential backoff."""

    max_attempts: int = 3
    backoff_base_seconds: float = 1.0
    backoff_multiplier: float = 2.0
    max_backoff_seconds: float = 30.0

    def delay_for(self, attempt: int) -> float:
        delay = self.backoff_base_seconds * (self.backoff_multiplier ** max(0, attempt - 1))
        return min(delay, self.max_backoff_seconds)

    def run(
        self,
        operation: Callable[[], Any],
        *,
        sleep: Callable[[float], None] = time.sleep,
        retry_on: tuple[type[BaseException], ...] = (RateLimitedError, SourceError),
    ) -> Any:
        """Run ``operation`` with bounded retries.

        The last failure is re-raised so the caller records the error;
        the failure is never swallowed.
        """
        last_error: BaseException | None = None
        for attempt in range(1, max(1, self.max_attempts) + 1):
            try:
                return operation()
            except (SourceProtocolError, UnauthorizedAccessError, SourceBlockedError):
                # A reply that does not match the documented contract, a
                # rejected credential, or a source that refuses automated
                # access is not a transient failure: retrying it only
                # burns quota and hammers a source that said no.
                raise
            except retry_on as exc:
                last_error = exc
                if attempt >= self.max_attempts:
                    break
                delay = self.delay_for(attempt)
                if isinstance(exc, RateLimitedError) and exc.retry_after and attempt == 1:
                    # The provider's own hint wins for the first wait;
                    # later waits use the exponential backoff.
                    delay = min(float(exc.retry_after), self.max_backoff_seconds)
                sleep(delay)
        assert last_error is not None
        raise last_error


class ContactSourceAdapter:
    """Base class for every contact source."""

    name: str = "base"
    type: str = "base"
    dialect: str = "plain"
    capabilities: SourceCapabilities = SourceCapabilities()
    #: How many records one provider page normally holds.  It is the
    #: signal used to decide whether another page is worth fetching.
    per_page: int = 100

    def __init__(self, source_config: dict | None = None, *, policy: RetryPolicy | None = None):
        self.source_config = dict(source_config or {})
        self.policy = policy or RetryPolicy()
        self.config = self.source_config

    # -- capability checks ------------------------------------------------
    @property
    def permission_basis(self) -> str:
        return str(self.source_config.get("permission_basis", "unspecified"))

    def assert_can_execute(self) -> None:
        """Refuse to run when the source does not authorize collection.

        A source that only authorizes manual export/import must be used
        through the import workflow, never by an automatic run.
        """
        if self.source_config.get("enabled") is False:
            raise SourceRestrictedError(f"source '{self.name}' is disabled")
        if not self.capabilities.bulk_extraction_allowed:
            raise SourceRestrictedError(
                f"source '{self.name}' does not authorize bulk extraction; "
                "use the manual import workflow "
                f"(manage.py import_contacts --source {self.name} --file <export.csv>)"
            )

    def supports_query(self, query: Any) -> bool:
        """Whether this adapter can execute the given query entry."""
        return True

    def page_size_for(self, query: Any) -> int:
        """The number of records a page of ``query`` normally holds.

        The acquisition loop uses it to decide whether another page is
        worth requesting.  A source whose "page" is a single public
        document (a company team page) returns 1, so the loop keeps
        going until a page holds no new record.
        """
        return self.per_page

    def check_access_local(self) -> dict[str, Any]:
        """The local checks only: no network call is made.

        The result describes whether the source is enabled, whether its
        credential is present and whether it authorizes the intended
        collection mode.
        """
        from apps.leadgen.config import env_secret

        token_env = self.source_config.get("token_env") or self.source_config.get(
            "api_key_env"
        )
        credential_present = bool(env_secret(token_env))
        return {
            "source": self.name,
            "type": self.type,
            "enabled": self.source_config.get("enabled", True) is not False,
            "permission_basis": self.permission_basis,
            "bulk_extraction_allowed": self.capabilities.bulk_extraction_allowed,
            "credential_env": token_env,
            "credential_present": credential_present,
            "authenticated": credential_present
            or not self.capabilities.requires_credentials,
            "supports_pagination": self.capabilities.supports_pagination,
            "requires_credentials": self.capabilities.requires_credentials,
            "notes": self.capabilities.notes,
        }

    def check_access(self) -> dict[str, Any]:
        """Verify that the source can be used.

        The default implementation performs the local checks only
        (enabled, credential present, permission basis).  An adapter
        that talks to a provider overrides this method and performs the
        provider's own authentication probe, so that an unusable source
        fails before a run starts instead of half way through it.
        """
        return self.check_access_local()

    # -- execution --------------------------------------------------------
    def fetch(self, query: Any, *, dry_run: bool = False) -> FetchResult:
        """Fetch records for a query.

        The default implementation runs ``_fetch`` through the retry
        policy.  Adapters that need a custom dry-run behaviour override
        this method.
        """
        self.assert_can_execute()
        if dry_run:
            return FetchResult(checkpoint={"dry_run": True})
        return self.policy.run(lambda: self._fetch(query))

    def _fetch(self, query: Any) -> FetchResult:  # pragma: no cover - abstract
        raise NotImplementedError

    # -- helpers ----------------------------------------------------------
    def iter_records(self, query: Any) -> Iterator[RawContactRecord]:
        result = self.fetch(query)
        yield from result.records


def is_valid_http_url(url: str | None) -> bool:
    """True when ``url`` is an absolute http(s) URL with a host."""
    raw = (url or "").strip()
    if not raw:
        return False
    try:
        parsed = urlparse(raw)
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def unique_records(records: Iterable[RawContactRecord]) -> list[RawContactRecord]:
    """De-duplicate a batch by source record id, keeping the first."""
    seen: set[tuple[str, str]] = set()
    result: list[RawContactRecord] = []
    for record in records:
        key = (record.source_name, record.source_record_id)
        if key in seen:
            continue
        seen.add(key)
        result.append(record)
    return result
