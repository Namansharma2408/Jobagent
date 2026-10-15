"""ATS-first discovery layer.

Public, browser-less job discovery for ATS providers (greenhouse, lever,
ashby). Uses each provider's official public job-posting interface over
plain HTTP — never Playwright, never authentication, never evasion.

Conventions follow the existing codebase:
- logging via :mod:`logging` (``logger = logging.getLogger(__name__)``)
- pacing via :mod:`apps.pacing` (token buckets, backoff, circuit breakers)
- persistence via :mod:`apps.discovery.models` (``DiscoveredJob``)
- filtering/scoring via :mod:`apps.discovery.filtering` /
  :mod:`apps.discovery.scoring`
"""

from apps.discovery.ats.registry import ATSProviderRegistry, get_ats_registry

__all__ = ["ATSProviderRegistry", "get_ats_registry"]
