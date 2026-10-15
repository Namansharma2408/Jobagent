"""Deterministic provider used by tests and dry runs."""

from __future__ import annotations

from apps.discovery.identity import canonicalize_url
from apps.discovery.providers.base import (
    JobCandidate,
    NormalizedJob,
    RawJob,
)


class FakeDiscoveryProvider:
    name = "fake"

    def __init__(self, raw_jobs: list[RawJob] | None = None) -> None:
        self.raw_jobs = list(raw_jobs or [])
        self.searches = 0
        self.fetches = 0

    def search(self, query) -> list[JobCandidate]:
        self.searches += 1
        return [
            JobCandidate(
                provider=self.name, url=job.url, search_query=",".join(query.keywords)
            )
            for job in self.raw_jobs
        ]

    def fetch_job(self, candidate: JobCandidate) -> RawJob:
        self.fetches += 1
        for job in self.raw_jobs:
            if job.url == candidate.url:
                return job
        raise KeyError(candidate.url)

    def normalize(self, raw: RawJob) -> NormalizedJob:
        remote = (
            True
            if raw.location and "remote" in raw.location.lower()
            else None
        )
        return NormalizedJob(
            provider=self.name,
            canonical_url=canonicalize_url(raw.url),
            title=raw.title,
            company=raw.company,
            external_job_id=raw.external_job_id,
            description=raw.description,
            location=raw.location,
            remote=remote,
            employment_type=raw.employment_type,
            parser_version="fake_v1",
            source_metadata=dict(raw.metadata),
        )
