"""Provider contract for discovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol


@dataclass
class JobCandidate:
    provider: str
    url: str
    discovered_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    search_query: str | None = None


@dataclass
class RawJob:
    provider: str
    url: str
    title: str = ""
    company: str = ""
    description: str | None = None
    location: str | None = None
    employment_type: str | None = None
    external_job_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class NormalizedJob:
    provider: str
    canonical_url: str
    title: str
    company: str
    external_job_id: str | None = None
    description: str | None = None
    location: str | None = None
    remote: bool | None = None
    employment_type: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str | None = None
    skills: list[str] = field(default_factory=list)
    application_url: str | None = None
    application_provider: str | None = None
    source_metadata: dict[str, Any] = field(default_factory=dict)
    parser_version: str = "v1"
    # --- ATS enrichment (optional; None when the provider does not expose it).
    # Added for the ATS-first discovery layer; all pre-existing call sites
    # keep working because every new field defaults to None.
    department: str | None = None
    team: str | None = None
    workplace_type: str | None = None
    job_level: str | None = None
    job_url: str | None = None
    published_at: str | None = None
    updated_at: str | None = None
    board_token: str | None = None


class DiscoveryProvider(Protocol):
    name: str

    def search(self, query) -> list[JobCandidate]: ...

    def fetch_job(self, candidate: JobCandidate) -> RawJob: ...

    def normalize(self, raw: RawJob) -> NormalizedJob: ...
