"""Discovery engine: SearchRequest -> sources -> providers -> SQLite.

The engine knows NOTHING about Greenhouse/Lever/Ashby internals. It:

1. loads enabled sources from the source registry (``JobSource`` rows)
2. selects compatible ones (enabled, health, geography, provider
   availability, priority) via :mod:`apps.discovery.sources.registry`
3. groups work by provider implicitly (one provider instance per source,
   sequential — per-provider token buckets bound the rate)
4. invokes ``provider.discover_jobs`` polymorphically
5. applies the ``SearchRequest`` post-hoc to normalized jobs
6. persists via the existing worker primitives (upsert/dedup ->
   filter/score -> ``DiscoveredJob``), preserving application state
7. records per-source health so one failing source never stops the rest

Company ATS boards and future global feeds share this path: a source is
a ``(provider, identifier)`` pair plus metadata, never a code branch.
"""

from __future__ import annotations

import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from django.db import transaction
from django.utils import timezone as django_timezone

from apps.core.config import settings
from apps.discovery.ats.base import ATSProviderRegistry, get_ats_registry
from apps.discovery.ats.types import (
    ATSCompany,
    ATSAuthorizationError,
    ATSConfigurationError,
    ATSMetrics,
    ATSRateLimited,
    ATSTransientError,
)
from apps.discovery.ats.worker import (
    _apply_filter_and_score,
    _record_provenance,
    link_cross_source_duplicates,
    mark_stale_jobs,
    upsert_job,
)
from apps.discovery.filtering import FilterConfig
from apps.discovery.queue import queue_depth
from apps.notifications.sinks import (
    LogNotificationSink,
    NotificationEvent,
    NotificationSink,
    notify_safely,
)
from apps.pacing.errors import ErrorClass, classify_error
from apps.discovery.models import DiscoveryRun, JobSource
from apps.discovery.sources.registry import select_sources
from apps.discovery.sources.search import SearchRequest, matches_search

# Side-effect registration of the built-in providers (see registry.py).
import apps.discovery.ats.ashby  # noqa: F401
import apps.discovery.ats.greenhouse  # noqa: F401
import apps.discovery.ats.indeed  # noqa: F401
import apps.discovery.ats.lever  # noqa: F401

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def source_to_company(source: JobSource) -> ATSCompany:
    """Adapt a registry source to the provider call shape."""
    return ATSCompany(
        name=source.name,
        ats_provider=source.provider,
        ats_identifier=source.identifier or "",
        careers_url=source.careers_url or "",
        enabled=source.enabled,
    )


def _touch_run(run: DiscoveryRun, dry_run: bool, fields: list[str]) -> None:
    """Persist run counters in WRITE mode; mutate in memory for dry-run.

    Dry-run performs zero database mutation: counters are still tracked on
    the (unsaved) run instance so reports stay consistent, but nothing is
    written.
    """
    if not dry_run:
        run.save(update_fields=fields)


def validate_report(run: DiscoveryRun, report: dict[str, Any]) -> None:
    """Assert internally consistent metric semantics. Raises AssertionError.

    Invariants (WRITE and DRY-RUN alike)::

        sum(jobs_found) == run.candidates
        sum(jobs_matched) <= sum(jobs_found)
        sum(jobs_persisted) <= sum(jobs_matched)
        sum(jobs_inserted) + sum(jobs_duplicates) == sum(jobs_persisted)
        run.unique_jobs == sum(jobs_inserted)
        run.duplicates == sum(jobs_duplicates)

    DRY-RUN additionally requires ``jobs_persisted == 0`` everywhere and
    reports intent via ``jobs_would_persist`` (never "persisted").
    """
    sources = report.get("sources", [])
    found = sum(o.get("jobs_found", 0) for o in sources)
    matched = sum(o.get("jobs_matched", 0) for o in sources)
    persisted = sum(o.get("jobs_persisted", 0) for o in sources)
    inserted = sum(o.get("jobs_inserted", 0) for o in sources)
    duplicates = sum(o.get("jobs_duplicates", 0) for o in sources)
    updated = sum(o.get("jobs_updated", 0) for o in sources)
    unchanged = sum(o.get("jobs_unchanged", 0) for o in sources)
    assert run.candidates == found, f"candidates={run.candidates} found={found}"
    assert matched <= found, f"matched={matched} > found={found}"
    assert persisted <= matched, f"persisted={persisted} > matched={matched}"
    assert inserted + duplicates == persisted, (
        f"inserted={inserted} + duplicates={duplicates} != persisted={persisted}"
    )
    assert updated + unchanged == duplicates, (
        f"updated={updated} + unchanged={unchanged} != duplicates={duplicates}"
    )
    assert run.unique_jobs == inserted, (
        f"unique={run.unique_jobs} != inserted={inserted}"
    )
    assert run.duplicates == duplicates, (
        f"duplicates={run.duplicates} != {duplicates}"
    )
    if report.get("dry_run"):
        assert persisted == 0, f"dry-run persisted={persisted}"
        would = sum(o.get("jobs_would_persist", 0) for o in sources)
        assert would <= matched, f"would_persist={would} > matched={matched}"


def _record_source_success(
    source: JobSource,
    strained: bool,
    stats: dict[str, Any] | None = None,
) -> str:
    """Mark a source healthy after a run. Returns the new health status."""
    source.last_success_at = django_timezone.now()
    source.consecutive_failures = 0
    source.health_status = (
        JobSource.HealthStatus.DEGRADED
        if strained
        else JobSource.HealthStatus.HEALTHY
    )
    fields = [
        "last_success_at",
        "consecutive_failures",
        "health_status",
    ]
    if stats:
        metadata = dict(source.source_metadata or {})
        metadata["last_run"] = {
            "at": django_timezone.now().isoformat(),
            **stats,
        }
        source.source_metadata = metadata
        fields.append("source_metadata")
    source.save(update_fields=fields)
    return source.health_status


def _classify_fetch_error(exc: BaseException) -> ErrorClass:
    """Reuse the existing retry matrix for provider fetch failures.

    ATS error types short-circuit the text matcher: configuration errors
    (bad board token) and authorization errors (no authorized interface /
    missing permission) are never retryable, rate-limit/transient errors
    always are. Anything else falls back to :func:`classify_error`.
    """
    if isinstance(exc, ATSAuthorizationError):
        return ErrorClass.PROVIDER_RESTRICTION
    if isinstance(exc, ATSConfigurationError):
        return ErrorClass.PROVIDER_RESTRICTION
    if isinstance(exc, ATSRateLimited):
        return ErrorClass.RATE_LIMIT
    if isinstance(exc, ATSTransientError):
        return ErrorClass.TRANSIENT_NETWORK
    return classify_error(exc)


# Error classes where retrying cannot help (config/auth/restriction side):
# escalate to FAILING immediately instead of burning three runs.
_FATAL_ERROR_CLASSES = frozenset(
    {
        ErrorClass.AUTHENTICATION,
        ErrorClass.CAPTCHA,
        ErrorClass.IDENTITY_VERIFICATION,
        ErrorClass.PROVIDER_RESTRICTION,
        ErrorClass.INVALID_FORM,
        ErrorClass.DUPLICATE,
    }
)


def _record_source_failure(
    source: JobSource, *, error_class: ErrorClass | None = None
) -> str:
    """Mark a source failure. Returns the new health status."""
    source.last_failure_at = django_timezone.now()
    if error_class in _FATAL_ERROR_CLASSES:
        # Retrying cannot help (bad identifier, auth, restriction):
        # escalate to FAILING immediately instead of burning three runs.
        source.consecutive_failures = max(
            (source.consecutive_failures or 0) + 1, 3
        )
    else:
        source.consecutive_failures = (source.consecutive_failures or 0) + 1
    if source.consecutive_failures >= 3:
        source.health_status = JobSource.HealthStatus.FAILING
    else:
        source.health_status = JobSource.HealthStatus.DEGRADED
    source.save(
        update_fields=[
            "last_failure_at",
            "consecutive_failures",
            "health_status",
        ]
    )
    return source.health_status


@dataclass
class _Fetched:
    """One source's fetch result (sequential or worker-thread produced)."""

    source: JobSource
    provider: Any | None
    company: ATSCompany
    jobs: list[Any] = None  # type: ignore[assignment]
    error: BaseException | None = None
    fetch_ms: float = 0.0

    def __post_init__(self) -> None:
        if self.jobs is None:
            self.jobs = []


class DiscoveryEngine:
    """Source-driven discovery. One instance per run; stateless otherwise."""

    def __init__(
        self,
        *,
        registry: ATSProviderRegistry | None = None,
        filter_config: FilterConfig | None = None,
        threshold: float | None = None,
        sink: NotificationSink | None = None,
    ) -> None:
        self._registry = registry or get_ats_registry()
        self._filter_config = filter_config or FilterConfig()
        self._threshold = (
            settings.ready_score_threshold if threshold is None else threshold
        )
        self._sink: NotificationSink = sink or LogNotificationSink()

    @property
    def registry_names(self) -> list[str]:
        return self._registry.names

    def execute(
        self,
        search: SearchRequest,
        *,
        provider: str | None = None,
        limit_sources: int | None = None,
        dry_run: bool = False,
        max_workers: int | None = None,
    ) -> tuple[DiscoveryRun, dict[str, Any]]:
        """Run source-driven discovery for ``search``.

        Returns ``(run, report)`` where report holds per-provider metrics,
        per-source outcomes, and skipped sources. A single source failing
        (bad identifier, outage, rate limit) is recorded and skipped —
        remaining sources/providers always continue.

        ``max_workers`` enables bounded concurrent fetching: sources are
        fetched on worker threads (per-provider budgets bound same-provider
        concurrency; each source gets a fresh provider instance and the
        existing token buckets/circuit breakers still throttle). SQLite
        persistence always stays sequential in selection order. ``None``
        (default) keeps the fully sequential path.
        """
        selection = select_sources(search, provider=provider,
                                     registry=self._registry)
        sources = selection.sources
        if limit_sources is not None:
            sources = sources[: max(0, limit_sources)]

        # DRY-RUN creates NO database rows: the run instance below is never
        # saved, and _touch_run() skips every run.save(). WRITE mode persists
        # the run row and per-source batches transactionally.
        run = DiscoveryRun(
            run_id=uuid.uuid4().hex[:12],
            provider="engine",
            query=self._describe_search(search)[:2000],
            status="RUNNING",
        )
        if not dry_run:
            run.save()
        per_provider: dict[str, ATSMetrics] = {}
        outcomes: list[dict[str, Any]] = []
        remaining = search.max_results
        started = time.monotonic()

        # Never fetch when the requested result cap is zero or negative.
        # With a finite cap, concurrent fetching is done in bounded batches;
        # this limits speculative work to at most one batch instead of calling
        # every selected provider before the cap is evaluated.
        concurrent = max_workers is not None and max_workers > 1
        if remaining is not None and remaining <= 0:
            batches: list[list[JobSource]] = []
        elif concurrent:
            batch_size = max_workers if remaining is None else min(max_workers, max(1, remaining))
            batches = [sources[i:i + batch_size] for i in range(0, len(sources), batch_size)]
        else:
            batches = [[source] for source in sources]

        stop = False
        for batch in batches:
            prefetched = self._fetch_concurrent(batch, max_workers) if concurrent else {}
            for source in batch:
                outcome = self._run_source(
                    source, search, run=run, per_provider=per_provider,
                    remaining=remaining, dry_run=dry_run,
                    prefetched=prefetched.get(source.pk),
                )
                outcomes.append(outcome)
                if remaining is not None:
                    consumed = (
                        outcome["jobs_would_persist"]
                        if dry_run
                        else outcome["jobs_persisted"]
                    )
                    remaining = max(0, remaining - consumed)
                    if remaining <= 0:
                        logger.info("[engine] run=%s max_results reached", run.run_id)
                        stop = True
                        break
            if stop:
                break

        run.status = "COMPLETED"
        run.finished_at = _now()
        if not dry_run:
            run.save()

        try:
            from apps.pacing.metrics import get_metrics

            pacing_metrics = get_metrics()
            for metrics in per_provider.values():
                pacing_metrics.increment("jobs_discovered", metrics.jobs_found)
                pacing_metrics.increment("jobs_filtered", metrics.jobs_rejected)
        except Exception:
            pass

        report = {
            "dry_run": dry_run,
            "run_id": run.run_id,
            "per_provider": {n: m.to_dict() for n, m in per_provider.items()},
            "sources": outcomes,
            "skipped": [
                {"source": name, "reason": reason}
                for name, reason in selection.skipped
            ],
        }
        logger.info(
            "[engine] run=%s sources=%d elapsed=%.1fs report=%s",
            run.run_id,
            len(sources),
            time.monotonic() - started,
            {k: v for k, v in report["per_provider"].items()},
        )
        return run, report

    # -- internals ---------------------------------------------------

    @staticmethod
    def _describe_search(search: SearchRequest) -> str:
        bits = [f"query={search.query!r}"]
        if search.countries:
            bits.append(f"countries={','.join(search.countries)}")
        if search.locations:
            bits.append(f"locations={','.join(search.locations)}")
        if search.remote is not None:
            bits.append(f"remote={search.remote}")
        if search.employment_types:
            bits.append(f"types={','.join(search.employment_types)}")
        if search.departments:
            bits.append(f"depts={','.join(search.departments)}")
        return " ".join(bits)

    def _provider_budget(
        self, group: list[JobSource], max_workers: int
    ) -> int:
        """Max concurrent fetches for one provider's sources."""
        default = getattr(settings, "discovery_concurrency", 2) or 2
        per_source = max(
            (s.concurrency_limit or default for s in group), default=1
        )
        return max(1, min(max_workers, per_source, len(group)))

    def _fetch_one(self, source: JobSource) -> _Fetched:
        """Fetch one source (runs on a worker thread when concurrent)."""
        company = source_to_company(source)
        started = time.monotonic()
        try:
            provider = self._registry.get(source.provider)
        except KeyError as exc:
            return _Fetched(source, None, company, error=exc)
        try:
            jobs = provider.discover_jobs(
                company.name, company.ats_identifier
            )
        except Exception as exc:
            return _Fetched(
                source,
                provider,
                company,
                error=exc,
                fetch_ms=(time.monotonic() - started) * 1000.0,
            )
        return _Fetched(
            source,
            provider,
            company,
            jobs=jobs,
            fetch_ms=(time.monotonic() - started) * 1000.0,
        )

    def _fetch_concurrent(
        self, sources: list[JobSource], max_workers: int
    ) -> dict[int, _Fetched]:
        """Fetch all sources with bounded concurrency (Phase 19/20).

        One pool across providers; a per-provider semaphore enforces each
        provider's budget (source ``concurrency_limit`` or the configured
        default). A slow/hung provider holds only its own semaphore slots —
        unrelated providers keep flowing. Persistence is NOT concurrent:
        results are persisted sequentially in selection order afterwards.
        """
        import threading

        per_provider = max(1, max_workers)
        budgets: dict[str, int] = {}
        for source in sources:
            if source.provider not in budgets:
                budgets[source.provider] = self._provider_budget(
                    [s for s in sources if s.provider == source.provider],
                    per_provider,
                )
        semaphores = {
            name: threading.Semaphore(n) for name, n in budgets.items()
        }

        def _fallback_company(source: JobSource) -> ATSCompany:
            # Keep enough source context to report a setup failure even if the
            # normal source-to-company adapter itself raises unexpectedly.
            return ATSCompany(
                name=str(getattr(source, "name", "unknown source")),
                ats_provider=str(getattr(source, "provider", "unknown")),
                ats_identifier=str(getattr(source, "identifier", "") or ""),
                careers_url=str(getattr(source, "careers_url", "") or ""),
                enabled=bool(getattr(source, "enabled", False)),
            )

        def _guarded(source: JobSource) -> _Fetched:
            try:
                with semaphores[source.provider]:
                    return self._fetch_one(source)
            except Exception as exc:
                logger.exception(
                    "[engine] unexpected fetch-worker error for source %s", source.pk
                )
                try:
                    company = source_to_company(source)
                except Exception:
                    company = _fallback_company(source)
                return _Fetched(source, None, company, error=exc)

        pool_size = max(1, min(sum(budgets.values()), len(sources)))
        results: dict[int, _Fetched] = {}
        with ThreadPoolExecutor(
            max_workers=pool_size, thread_name_prefix="discover"
        ) as pool:
            futures = {pool.submit(_guarded, source): source for source in sources}
            for future in as_completed(futures):
                source = futures[future]
                try:
                    fetched = future.result()
                except Exception as exc:
                    # Last-resort protection in case the guarded wrapper itself
                    # fails. Preserve the result for this source, not a batch abort.
                    logger.exception(
                        "[engine] future failed unexpectedly for source %s", source.pk
                    )
                    try:
                        company = source_to_company(source)
                    except Exception:
                        company = _fallback_company(source)
                    fetched = _Fetched(source, None, company, error=exc)
                results[source.pk] = fetched
        return results

    def _notify_failing(
        self, source: JobSource, was: str, outcome: dict[str, Any]
    ) -> None:
        if (
            outcome.get("health")
            == JobSource.HealthStatus.FAILING
            != was
        ):
            notify_safely(
                self._sink,
                NotificationEvent(
                    kind="source_failing",
                    title=f"Source failing: {source.name}",
                    body=outcome.get("error", ""),
                    metadata={
                        "source": source.name,
                        "provider": source.provider,
                        "identifier": source.identifier,
                    },
                ),
            )

    def _run_source(
        self,
        source: JobSource,
        search: SearchRequest,
        *,
        run: DiscoveryRun,
        per_provider: dict[str, ATSMetrics],
        remaining: int | None,
        dry_run: bool,
        prefetched: _Fetched | None = None,
    ) -> dict[str, Any]:
        label = f"{source.name} [{source.provider}:{source.identifier or '-'}]"
        was_health = source.health_status
        metrics = per_provider.setdefault(
            source.provider, ATSMetrics(provider=source.provider)
        )
        outcome: dict[str, Any] = {
            "source": source.name,
            "provider": source.provider,
            "status": "ok",
            "jobs_found": 0,
            "jobs_matched": 0,
            "jobs_persisted": 0,
            "jobs_would_persist": 0,
            "jobs_inserted": 0,
            "jobs_duplicates": 0,
            "jobs_updated": 0,
            "jobs_unchanged": 0,
            "cross_source_links": 0,
            "backpressure_holds": 0,
            "jobs_staled": 0,
            "error_class": None,
            "health": source.health_status,
        }
        fetched = prefetched if prefetched is not None else self._fetch_one(source)
        provider, company = fetched.provider, fetched.company
        fetch_error, fetch_ms = fetched.error, fetched.fetch_ms
        if isinstance(fetch_error, KeyError):
            outcome.update(status="skipped", error=str(fetch_error))
            logger.warning("[engine] %s skipped: %s", label, fetch_error)
            return outcome

        if fetch_error is not None:
            exc = fetch_error
            error_class = _classify_fetch_error(exc)
            metrics.companies_failed += 1
            run.failures += 1
            _touch_run(run, dry_run, ["failures"])
            outcome.update(
                status="failed",
                error=f"{type(exc).__name__}: {exc}",
                error_class=error_class.value,
            )
            if not dry_run:
                outcome["health"] = _record_source_failure(
                    source, error_class=error_class
                )
            self._accumulate_http(provider, metrics)
            logger.warning("[engine] %s failed: %s: %s", label, type(exc).__name__, exc)
            self._notify_failing(source, was_health, outcome)
            return outcome

        if provider is None:
            outcome.update(status="skipped", error="provider unavailable")
            logger.warning("[engine] %s skipped: provider unavailable", label)
            return outcome

        normalized_jobs = fetched.jobs
        metrics.companies_processed += 1
        metrics.jobs_found += len(normalized_jobs)
        outcome["jobs_found"] = len(normalized_jobs)
        run.candidates += len(normalized_jobs)
        run.searches_attempted += 1
        _touch_run(run, dry_run, ["candidates", "searches_attempted"])
        self._accumulate_http(provider, metrics)
        metrics.total_request_ms += fetch_ms

        matched = [j for j in normalized_jobs if matches_search(j, search)]
        outcome["jobs_matched"] = len(matched)
        if remaining is not None:
            matched = matched[:remaining]

        if dry_run:
            # Intent only — never "persisted".
            outcome["jobs_would_persist"] = len(matched)
            return outcome

        keywords = search.search_keywords or (source.name,)
        metrics_before = (metrics.jobs_inserted, metrics.jobs_deduplicated)
        # Queue backpressure: when QUEUED is saturated, discovery and
        # persistence continue but passing jobs are held at DISCOVERED
        # instead of growing the application queue without bound.
        saturated = queue_depth() >= max(1, settings.max_queued)
        seen_ids: set[int] = set()
        try:
            # One transaction per source: a crash mid-batch rolls back this
            # source only; other sources/providers always continue.
            with transaction.atomic():
                for normalized in matched:
                    job, created = upsert_job(normalized, company, run_id=run.run_id)
                    if created:
                        metrics.jobs_inserted += 1
                        run.unique_jobs += 1
                        outcome["jobs_inserted"] += 1
                    else:
                        metrics.jobs_deduplicated += 1
                        run.duplicates += 1
                        outcome["jobs_duplicates"] += 1
                        if getattr(job, "_discovery_unchanged", False):
                            outcome["jobs_unchanged"] += 1
                        else:
                            outcome["jobs_updated"] += 1
                    seen_ids.add(job.pk)
                    _record_provenance(
                        job, normalized, run_id=run.run_id,
                        provider=source.provider, source_id=source.pk,
                    )
                    if link_cross_source_duplicates(job) is not None:
                        outcome["cross_source_links"] += 1
                    verdict = _apply_filter_and_score(
                        job,
                        normalized,
                        keywords=keywords,
                        filter_config=self._filter_config,
                        threshold=self._threshold,
                        metrics=metrics,
                        run=run,
                        promote=not saturated,
                    )
                    if verdict == "held":
                        outcome["backpressure_holds"] += 1
                    outcome["jobs_persisted"] += 1
        except Exception as exc:
            # Roll back in-memory counters to match the DB rollback above.
            metrics.jobs_inserted, metrics.jobs_deduplicated = metrics_before
            run.refresh_from_db()
            run.failures += 1
            _touch_run(run, dry_run, ["failures"])
            outcome.update(
                status="failed",
                error=f"persist:{type(exc).__name__}: {exc}",
                jobs_persisted=0,
                jobs_inserted=0,
                jobs_duplicates=0,
                jobs_updated=0,
                jobs_unchanged=0,
            )
            outcome["health"] = _record_source_failure(source)
            logger.warning("[engine] %s persist failed, rolled back: %s",
                           label, exc)
            self._notify_failing(source, was_health, outcome)
            return outcome
        _touch_run(
            run, dry_run,
            ["unique_jobs", "duplicates", "candidates", "searches_attempted"],
        )
        strained = bool(
            metrics.rate_limit_count or provider.metrics_snapshot.get("retry_count", 0)
        )
        outcome["health"] = _record_source_success(
            source,
            strained,
            stats={
                "jobs_found": outcome["jobs_found"],
                "jobs_matched": outcome["jobs_matched"],
                "jobs_persisted": outcome["jobs_persisted"],
                "latency_ms": round(fetch_ms, 1),
            },
        )
        if source.identifier:
            outcome["jobs_staled"] = mark_stale_jobs(
                provider=source.provider,
                identifier=source.identifier,
                seen_ids=seen_ids,
                grace_hours=settings.stale_job_hours,
            )
        return outcome

    @staticmethod
    def _accumulate_http(provider: Any, metrics: ATSMetrics) -> None:
        try:
            snapshot = provider.metrics_snapshot
        except Exception:
            return
        metrics.request_count += snapshot.get("request_count", 0)
        metrics.request_failures += snapshot.get("request_failures", 0)
        metrics.rate_limit_count += snapshot.get("rate_limit_count", 0)
        metrics.retry_count += snapshot.get("retry_count", 0)
