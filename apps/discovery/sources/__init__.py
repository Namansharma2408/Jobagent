"""Centralized job-source registry + source-driven discovery engine.

Layering (infrastructure first, providers plug in)::

    JobSource rows (SOURCE REGISTRY: configuration/data)
            |
            v
    ATSProviderRegistry (PROVIDER REGISTRY: Python implementations)
            |
            v
    DiscoveryEngine (SearchRequest -> eligible sources -> providers)
            |
            v
    NormalizedJob (existing model) -> upsert/dedup -> filter/score
            |
            v
    DiscoveredJob (existing SQLite) -> QUEUED -> application worker

The engine never contains provider-specific code: it loads sources,
selects compatible ones, looks up the provider by name, and invokes
``provider.discover_jobs`` polymorphically. Search criteria the provider
API cannot express server-side are applied post-hoc to normalized jobs
(all three ATS APIs are bulk-listing interfaces).
"""

from apps.discovery.sources.capabilities import (
    CAPABILITY_NAMES,
    provider_capabilities,
    supports,
)
from apps.discovery.sources.search import SearchRequest

__all__ = ["CAPABILITY_NAMES", "SearchRequest", "provider_capabilities", "supports"]
