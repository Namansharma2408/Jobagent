"""Source-registry helpers: CRUD + deterministic source selection.

The source registry is configuration/data (``JobSource`` rows). It never
fetches jobs. Selection here is deterministic filtering plus priority
ordering — no ranking model:

hard filters (exclude):
- ``enabled = False``
- ``health_status = disabled``
- provider not in the provider registry (nothing could run it)
- country mismatch (only when BOTH the search and the source name
  countries; a source with empty ``countries`` is treated as global)

ordering:
- ``priority`` ascending (lower first), then ``name`` for stability

Health states ``degraded``/``failing`` do NOT exclude a source — a
struggling source must never hide healthy ones, and skipping it forever
would prevent recovery detection. The engine tries it, isolates the
failure, and records the outcome.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from apps.discovery.models import JobSource
from apps.discovery.sources.search import SearchRequest

# Side-effect registration so provider lookups work (placed with imports:
# the engine only talks to the registry interface, never these classes).
import apps.discovery.ats.ashby  # noqa: F401
import apps.discovery.ats.greenhouse  # noqa: F401
import apps.discovery.ats.indeed  # noqa: F401
import apps.discovery.ats.lever  # noqa: F401

logger = logging.getLogger(__name__)


@dataclass
class SelectionResult:
    sources: list[JobSource] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)


def create_source(**kwargs: Any) -> JobSource:
    """Create a source row. ``provider`` is stored lowercase."""
    if "provider" in kwargs and kwargs["provider"]:
        kwargs["provider"] = str(kwargs["provider"]).strip().lower()
    source = JobSource(**kwargs)
    source.full_clean(exclude=None)
    source.save()
    logger.info(
        "[sources] added %s [%s:%s]",
        source.name,
        source.provider,
        source.identifier or "-",
    )
    return source


def get_source(source_id: int) -> JobSource:
    return JobSource.objects.get(pk=source_id)


def enable_source(source_id: int) -> JobSource:
    source = get_source(source_id)
    source.enabled = True
    if source.health_status == JobSource.HealthStatus.DISABLED:
        source.health_status = JobSource.HealthStatus.HEALTHY
        source.consecutive_failures = 0
    source.save(update_fields=["enabled", "health_status", "consecutive_failures"])
    return source


def disable_source(source_id: int) -> JobSource:
    source = get_source(source_id)
    source.enabled = False
    source.health_status = JobSource.HealthStatus.DISABLED
    source.save(update_fields=["enabled", "health_status"])
    return source


def update_source(source_id: int, **kwargs: Any) -> JobSource:
    source = get_source(source_id)
    if "provider" in kwargs and kwargs["provider"]:
        kwargs["provider"] = str(kwargs["provider"]).strip().lower()
    for attr, value in kwargs.items():
        setattr(source, attr, value)
    source.full_clean(exclude=None)
    source.save()
    return source


def list_sources(
    *, provider: str | None = None, include_disabled: bool = True
) -> list[JobSource]:
    queryset = JobSource.objects.all().order_by("priority", "name")
    if provider:
        queryset = queryset.filter(provider=provider.strip().lower())
    if not include_disabled:
        queryset = queryset.filter(enabled=True).exclude(
            health_status=JobSource.HealthStatus.DISABLED
        )
    return list(queryset)


def provider_for_source(source: JobSource):  # type: ignore[no-untyped-def]
    """Return the provider implementation for a source (KeyError if none)."""
    from apps.discovery.ats.base import get_ats_registry

    return get_ats_registry().get(source.provider)


def _geography_ok(source: JobSource, search: SearchRequest) -> bool:
    if not search.countries:
        return True
    wanted = {c.lower() for c in search.countries}
    covered = {c.lower() for c in (source.countries or []) if c}
    if not covered:
        return True  # global / unknown coverage: try it, filter post-hoc
    if wanted & covered:
        return True
    if source.region and source.region.lower() in wanted:
        return True
    return False


def select_sources(
    search: SearchRequest,
    *,
    provider: str | None = None,
    registry: Any | None = None,
) -> SelectionResult:
    """Deterministic eligible-source selection for a search."""
    if registry is None:
        from apps.discovery.ats.base import get_ats_registry

        registry = get_ats_registry()
    result = SelectionResult()
    queryset = JobSource.objects.filter(enabled=True).exclude(
        health_status=JobSource.HealthStatus.DISABLED
    )
    if provider:
        queryset = queryset.filter(provider=provider.strip().lower())
    candidates = list(queryset.order_by("priority", "name"))

    for source in candidates:
        name = f"{source.name} [{source.provider}:{source.identifier or '-'}]"
        if source.provider not in registry.names:
            result.skipped.append((name, f"unknown provider {source.provider!r}"))
            continue
        if not _geography_ok(source, search):
            result.skipped.append((name, "country mismatch"))
            continue
        result.sources.append(source)
    return result
