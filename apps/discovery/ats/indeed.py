"""Indeed discovery provider — deliberately fail-closed.

Verified on 2026-10-17 against Indeed's own documentation and legal
pages (see ``docs/indeed_integration.md`` for the full record):

- There is **no authorized job-seeker search/job-listing API for this
  application**. Indeed's public Job Search (Publisher) API is legacy and
  no longer documented or available for new integrations (third-party
  reports cite retirement between 2020 and 2024, but the dates cannot be
  verified from Indeed's current documentation).
- Every interface Indeed documents today is employer/ATS/advertiser-side
  (Job Sync, Indeed Apply, Candidate/Disposition Sync, Sponsored Jobs,
  Hiring Lab) and cannot search jobs for an individual job seeker. The
  Indeed MCP server is the only job-seeker-facing AI interface, but it is
  a beta "Claude Connector"-only integration authenticated with the job
  seeker's own Indeed login — it is not provisioned for this application.
- Indeed's Developer Agreement requires Indeed's *written approval* of an
  integration before first use, and its Terms of Service prohibit
  automated access ("bots, scrapers, spiders, AI or Agentic AI") without
  express written permission; ``robots.txt`` disallows ``/viewjob``,
  ``/rc/`` and ``/pagead/`` for all agents, and automating Indeed Apply
  is separately prohibited.

Therefore this provider is a **boundary, not a transport**:

- It performs NO network calls, ever. There is no endpoint URL, no
  credential handling, and nothing to scrape. (The base class still
  constructs an unused requests.Session; no request is ever issued.)
- ``discover_jobs`` raises :class:`ATSAuthorizationError` (non-retryable,
  classified as ``PROVIDER_RESTRICTION``) so any attempt to wire Indeed
  into discovery fails observably, escalates the source health to
  ``failing`` on the first run, and produces an actionable log line
  instead of burning retries or inventing data.
- Seeded Indeed sources are ``enabled=False``
  (``data/job_sources_seed.json``); enabling one by hand is the only way
  to reach this provider, and it will fail closed with the reason below.

To ever enable Indeed legitimately, Indeed must first provision an
authorized interface (written permission / partner access). Only then
should this module be replaced with a real client honoring the documented
quotas, pagination and data-use restrictions.
"""

from __future__ import annotations

from apps.discovery.ats.base import ATSProvider, register_ats_provider
from apps.discovery.ats.types import ATSAuthorizationError
from apps.discovery.providers.base import NormalizedJob

PARSER_VERSION = "ats_indeed_blocked_v1"

BLOCKED_REASON = (
    "Indeed has no authorized job-seeker search API for this application: "
    "the public Job Search/Publisher API is legacy and no longer "
    "documented or available for new integrations (retirement dates are "
    "reported by third parties and are not verifiable from Indeed's current "
    "docs); the remaining Indeed APIs are employer/ATS/advertiser-side "
    "(Job Sync, Indeed Apply, Candidate/Disposition Sync, Sponsored Jobs); "
    "Indeed's docs also show a jobSearch GraphQL example gated behind an "
    "unprovisioned 'job-retrieval-service', and the Indeed MCP server is "
    "beta and documented as Claude-Connector-only (job-seeker login), not "
    "provisioned here. Indeed's Terms of Service prohibit automated access "
    "and scraping without express written permission, and the Developer "
    "Agreement requires written approval of any integration. Obtain Indeed "
    "written permission / partner provisioning first. See "
    "docs/indeed_integration.md."
)


@register_ats_provider("indeed")
class IndeedProvider(ATSProvider):
    """Fail-closed Indeed boundary (no network, no scraping)."""

    name = "indeed"
    #: No capability can be advertised: there is no authorized interface
    #: to search, filter, paginate, or return jobs from.
    capabilities = frozenset()

    def discover_jobs(
        self, company: str, identifier: str
    ) -> list[NormalizedJob]:
        """Always raise: Indeed is not authorized for discovery.

        Raises:
            ATSAuthorizationError: non-retryable, fatal. Never performs a
            network call and never returns fabricated jobs.
        """
        raise ATSAuthorizationError(self.name, BLOCKED_REASON)

    def normalize_posting(
        self, posting: dict, *, company: str, identifier: str
    ) -> NormalizedJob | None:
        """Unreachable: :meth:`discover_jobs` never yields postings.

        Returns ``None`` (skip) rather than raising so generic tooling
        that probes provider contracts cannot misinterpret the result
        as a live, working normalizer.
        """
        return None


__all__ = ["IndeedProvider", "BLOCKED_REASON", "PARSER_VERSION"]
