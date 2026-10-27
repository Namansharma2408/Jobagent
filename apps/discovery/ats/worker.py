"""ATS discovery worker: company -> provider -> persist -> filter/score.

Pipeline per company (browser-free for greenhouse/lever/ashby)::

    provider = registry.get(company.ats_provider)
    jobs = provider.discover_jobs(company.name, company.ats_identifier)
    upsert (dedup) -> filter -> score -> QUEUED / DISCOVERED / FILTERED

State contract (existing ``ApplicationState`` — there is no
``READY_TO_APPLY`` literal; the pipeline's ready state is ``QUEUED``,
claimed later by the application worker)::

    NEW -> DISCOVERED -> (FILTERED | QUEUED) -> PREPARING -> READY -> ...

Discovery NEVER overwrites jobs that already left the discovery stage:
any status outside ``{DISCOVERED, FILTERED, QUEUED}`` (SUBMITTED,
SUBMITTING, FAILED, UNKNOWN_SUBMISSION_STATE, ...) keeps its status
and score; only descriptive fields + ``last_seen_at`` are refreshed.
In particular an already-applied job is never reset to DISCOVERED.

Dedup identity: ``(provider, external_job_id)`` preferred (stable
provider IDs); ``(provider, canonical_url)`` fallback when the provider
exposes no ID. Title alone is never used.

Provider isolation: one company's failure (bad identifier, outage,
rate limit) is logged + counted and discovery continues with the next
company/provider.
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone as django_timezone

from apps.core.config import settings
from apps.discovery.ats.base import ATSProviderRegistry, get_ats_registry
from apps.discovery.ats.types import ATSCompany, ATSMetrics
from apps.discovery.filtering import FilterConfig, evaluate_filters
from apps.discovery.identity import canonicalize_url, job_content_hash
from apps.discovery.models import (
    DiscoveredJob,
    DiscoveryRun,
    JobDiscoverySource,
    JobSnapshot,
)
from apps.discovery.queue import queue_depth
from apps.discovery.scoring import score_job
from apps.pacing.state_machine import ApplicationState, can_transition

# Import providers for side-effect registration. The worker depends on
# the registry interface, not on these concrete classes.
import apps.discovery.ats.ashby  # noqa: F401
import apps.discovery.ats.greenhouse  # noqa: F401
import apps.discovery.ats.indeed  # noqa: F401
import apps.discovery.ats.lever  # noqa: F401

logger = logging.getLogger(__name__)

# Statuses discovery is allowed to move. Anything else (SUBMITTED,
# SUBMITTING, FAILED, UNKNOWN_SUBMISSION_STATE, REQUIRES_HUMAN, ...)
# is owned by the application worker — hands off.
MUTABLE_STATUSES = frozenset(
    {
        ApplicationState.DISCOVERED.value,
        ApplicationState.FILTERED.value,
        ApplicationState.QUEUED.value,
    }
)

_METADATA_CAP = 8000


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _trace_metadata(normalized: Any, company: ATSCompany) -> dict[str, Any]:
    """Small, traceable source_metadata for every ATS job."""
    base = dict(normalized.source_metadata or {})
    base.update(
        {
            "discovery_source": normalized.provider,
            "provider_job_id": normalized.external_job_id,
            "board_token": getattr(normalized, "board_token", None)
            or company.ats_identifier,
            "ats_company": company.name,
            "ats_identifier": company.ats_identifier,
            "discovered_at": _now().isoformat(),
        }
    )
    if normalized.department:
        base.setdefault("department", normalized.department)
    if normalized.team:
        base.setdefault("team", normalized.team)
    if getattr(normalized, "workplace_type", None):
        base.setdefault("workplace_type", normalized.workplace_type)
    if getattr(normalized, "job_url", None):
        base.setdefault("job_url", normalized.job_url)
    # Avoid huge payloads: keep structured metadata, never raw HTML dumps.
    import json as _json

    raw = _json.dumps(base, default=str)
    if len(raw) > _METADATA_CAP:
        base.pop("offices", None)
        base.pop("metadata", None)
    return base


def upsert_job(
    normalized: Any,
    company: ATSCompany,
    *,
    run_id: str = "",
) -> tuple[DiscoveredJob, bool]:
    """Insert or refresh one normalized job. Returns (job, created)."""
    canonical = canonicalize_url(normalized.canonical_url)
    external_id = (normalized.external_job_id or "").strip() or None

    existing: DiscoveredJob | None = None
    if external_id:
        existing = (
            DiscoveredJob.objects.filter(
                provider=normalized.provider, external_job_id=external_id
            ).first()
        )
    if existing is None:
        existing = (
            DiscoveredJob.objects.filter(
                provider=normalized.provider, canonical_url=canonical
            ).first()
        )

    metadata = _trace_metadata(normalized, company)
    content = job_content_hash(normalized)

    if existing is not None:
        if existing.content_hash == content:
            # Byte-identical content: touch last_seen_at only. No field
            # rewrites, no state changes, minimal write amplification.
            existing.last_seen_at = _now()
            existing.save(update_fields=["last_seen_at"])
            existing._discovery_unchanged = True
            return existing, False
        existing.title = (normalized.title or "")[:255]
        existing.company = normalized.company
        existing.description = normalized.description
        existing.location = normalized.location
        existing.remote = normalized.remote
        existing.employment_type = normalized.employment_type
        existing.salary_min = normalized.salary_min
        existing.salary_max = normalized.salary_max
        existing.currency = normalized.currency
        existing.application_url = normalized.application_url
        existing.application_provider = normalized.application_provider
        merged = dict(existing.source_metadata or {})
        merged.update(metadata)
        existing.source_metadata = merged
        existing.content_hash = content
        existing.last_seen_at = _now()
        existing.save(
            update_fields=[
                "title",
                "company",
                "description",
                "location",
                "remote",
                "employment_type",
                "salary_min",
                "salary_max",
                "currency",
                "application_url",
                "application_provider",
                "source_metadata",
                "content_hash",
                "last_seen_at",
            ]
        )
        existing._discovery_unchanged = False
        return existing, False

    try:
        with transaction.atomic():
            job = DiscoveredJob.objects.create(
                provider=normalized.provider,
                external_job_id=external_id,
                canonical_url=canonical,
                title=(normalized.title or "")[:255],
                company=normalized.company,
                description=normalized.description,
                location=normalized.location,
                remote=normalized.remote,
                employment_type=normalized.employment_type,
                salary_min=normalized.salary_min,
                salary_max=normalized.salary_max,
                currency=normalized.currency,
                skills=list(normalized.skills or []),
                application_url=normalized.application_url,
                application_provider=normalized.application_provider,
                source_metadata=metadata,
                content_hash=content,
                parser_version=normalized.parser_version or "v1",
                status=ApplicationState.DISCOVERED.value,
            )
    except IntegrityError:
        # Lost a race with a concurrent insert: treat as duplicate.
        refetched = None
        if external_id:
            refetched = (
                DiscoveredJob.objects.filter(
                    provider=normalized.provider, external_job_id=external_id
                ).first()
            )
        if refetched is None:
            refetched = (
                DiscoveredJob.objects.filter(
                    provider=normalized.provider, canonical_url=canonical
                ).first()
            )
        if refetched is None:  # pragma: no cover - defensive
            raise
        refetched.last_seen_at = _now()
        refetched.save(update_fields=["last_seen_at"])
        refetched._discovery_unchanged = True
        return refetched, False
    job._discovery_unchanged = False
    return job, True


def _transition_if_legal(
    job: DiscoveredJob, target: str, *, where: str
) -> bool:
    """Move ``job`` to ``target`` only via a legal, atomic transition.

    Returns True when the job ends in ``target`` (already there or newly
    moved). Returns False when the transition is illegal per the
    ``ApplicationState`` machine (e.g. QUEUED -> DISCOVERED demotion) or
    when another worker moved the row concurrently — in both cases the
    database row is left untouched and the in-memory job is refreshed.
    """
    if job.status == target:
        return True
    if not can_transition(job.status, target):
        logger.debug(
            "[ats] %s: illegal transition %s -> %s refused",
            where,
            job.status,
            target,
        )
        return False
    updated = DiscoveredJob.objects.filter(
        pk=job.pk, status=job.status
    ).update(status=target)
    if updated != 1:
        # Lost a race (e.g. application worker claimed the job) — never
        # clobber; adopt current database state instead.
        job.refresh_from_db()
        logger.debug(
            "[ats] %s: transition %s -> %s lost race, now %s",
            where,
            job.status,
            target,
            job.status,
        )
        return False
    job.status = target
    return True


def _apply_filter_and_score(
    job: DiscoveredJob,
    normalized: Any,
    *,
    keywords: tuple[str, ...],
    filter_config: FilterConfig,
    threshold: float,
    metrics: ATSMetrics,
    run: DiscoveryRun | None,
    promote: bool = True,
) -> str:
    """Score a mutable job; return queued|held|filtered|scored|owned."""
    """Move a NEW or still-mutable job to FILTERED / QUEUED / DISCOVERED.

    Monotonic within discovery: promotion (DISCOVERED/FILTERED -> QUEUED)
    is allowed, demotion (QUEUED -> DISCOVERED, * -> FILTERED from QUEUED)
    is refused — the row keeps its status and only the score is refreshed.
    Every write is conditional on the observed status so a concurrent
    application-worker claim is never clobbered.

    When ``promote`` is False (queue backpressure) a passing job that is
    not already QUEUED is held at DISCOVERED instead of entering the
    queue; discovery/persistence continue normally. Returns one of
    ``queued|held|filtered|scored|owned``.
    """
    if job.status not in MUTABLE_STATUSES:
        # Owned by the application worker — never regress it.
        metrics.jobs_deduplicated += 1
        return "owned"
    where = f"job={job.pk}"
    result = evaluate_filters(normalized, filter_config)
    if not result.accepted:
        _transition_if_legal(
            job, ApplicationState.FILTERED.value, where=where
        )
        metrics.jobs_rejected += 1
        if run is not None:
            run.filtered += 1
            run.save(update_fields=["filtered"])
        return "filtered"
    scored = score_job(normalized, keywords=keywords, threshold=threshold)
    if scored.meets_threshold and (
        promote or job.status == ApplicationState.QUEUED.value
    ):
        new_status = ApplicationState.QUEUED.value
    else:
        new_status = ApplicationState.DISCOVERED.value
    _transition_if_legal(job, new_status, where=where)
    if scored.total != job.score:
        DiscoveredJob.objects.filter(pk=job.pk).update(score=scored.total)
        job.score = scored.total
    if scored.meets_threshold and job.status == ApplicationState.QUEUED.value:
        if run is not None:
            run.ready += 1
            run.save(update_fields=["ready"])
        return "queued"
    if scored.meets_threshold:
        return "held"
    return "scored"


def _normalize_company(name: str | None) -> str:
    return (name or "").strip().lower()


def link_cross_source_duplicates(job: DiscoveredJob) -> dict[str, Any] | None:
    """Record a conservative cross-source duplicate link (never merge).

    A different provider exposing the *same canonical URL* is (almost)
    certainly the same real-world posting reached through another channel
    (ATS board vs aggregator vs career site). The rows stay separate and
    keep their own status/provenance — only a traceable pointer is stored
    in ``source_metadata["cross_source"]`` on the later-seen row:

    - ``confidence="high"`` when the normalized company also matches
    - ``confidence="candidate"`` on URL match alone (kept separate)

    Title/company similarity alone NEVER links: too easy to merge two
    distinct postings ("Software Engineer" x 50). Returns the link dict
    or None when no same-URL row from another provider exists.
    """
    others = (
        DiscoveredJob.objects.filter(canonical_url=job.canonical_url)
        .exclude(pk=job.pk)
        .order_by("first_seen_at", "pk")
    )
    target = None
    for candidate in others:
        target = candidate
        break
    if target is None:
        return None
    confidence = (
        "high"
        if _normalize_company(target.company) == _normalize_company(job.company)
        and _normalize_company(job.company)
        else "candidate"
    )
    link = {
        "duplicate_of": target.pk,
        "provider": target.provider,
        "reason": "canonical_url_match",
        "confidence": confidence,
        "at": _now().isoformat(),
    }
    metadata = dict(job.source_metadata or {})
    metadata["cross_source"] = link
    DiscoveredJob.objects.filter(pk=job.pk).update(source_metadata=metadata)
    job.source_metadata = metadata
    logger.info(
        "[ats] cross-source link job=%s -> job=%s (%s, %s)",
        job.pk,
        target.pk,
        target.provider,
        confidence,
    )
    return link


def mark_stale_jobs(
    *,
    provider: str,
    identifier: str,
    seen_ids: set[int],
    grace_hours: float,
) -> int:
    """Flag postings of one source that vanished from the provider feed.

    Jobs attributed to ``(provider, identifier)`` whose ``last_seen_at``
    is older than ``grace_hours`` get
    ``source_metadata["source_status"] = "stale"`` (+ ``stale_since``).
    Nothing is deleted and status/score/claim/application fields are never
    touched: posting freshness and application state are separate concepts,
    so a SUBMITTED job gone from the feed keeps its application record.
    Returns the number of rows flagged.
    """
    if not identifier:
        return 0
    cutoff = _now() - timedelta(hours=grace_hours)
    candidates = (
        DiscoveredJob.objects.filter(
            provider=provider,
            source_metadata__ats_identifier=identifier,
            last_seen_at__lt=cutoff,
        )
    )
    if seen_ids:
        candidates = candidates.exclude(pk__in=seen_ids)
    count = 0
    now_iso = _now().isoformat()
    for job_id, metadata in candidates.values_list("pk", "source_metadata"):
        merged = dict(metadata or {})
        if merged.get("source_status") == "stale":
            continue
        merged["source_status"] = "stale"
        merged.setdefault("stale_since", now_iso)
        DiscoveredJob.objects.filter(pk=job_id).update(source_metadata=merged)
        count += 1
    if count:
        logger.info(
            "[ats] marked %d stale jobs for %s:%s", count, provider, identifier
        )
    return count


def _record_provenance(
    job: DiscoveredJob,
    normalized: Any,
    *,
    run_id: str,
    provider: str,
    source_id: int | None = None,
) -> None:
    JobDiscoverySource.objects.get_or_create(
        job=job,
        run_id=run_id,
        provider=provider,
        defaults={"query": normalized.company, "source_id": source_id},
    )
    try:
        with transaction.atomic():
            JobSnapshot.objects.create(
                job=job,
                raw_title=normalized.title[:255],
                raw_company=normalized.company[:255],
                raw_description=(normalized.description or "")[:10000],
                raw_location=(normalized.location or "")[:255],
                raw_url=normalized.canonical_url,
                raw_metadata=dict(normalized.source_metadata or {}),
                source_timestamp=_now(),
                parser_version=normalized.parser_version or "v1",
            )
    except Exception as exc:  # snapshots are debug aids; never break runs
        logger.debug("[ats] snapshot skipped for %s: %s", job.pk, exc)


def run_ats_discovery(
    companies: list[ATSCompany],
    *,
    registry: ATSProviderRegistry | None = None,
    filter_config: FilterConfig | None = None,
    threshold: float | None = None,
    keywords: tuple[str, ...] = (),
    max_companies: int | None = None,
) -> tuple[DiscoveryRun, dict[str, ATSMetrics]]:
    """Discover jobs for ``companies``. Provider failures never propagate.

    Returns (run, per_provider_metrics). Sequential by design: per-provider
    token buckets already bound the request rate, and serial execution
    keeps SQLite writes + backoff sleeps deterministic (no task explosion).
    """
    registry = registry or get_ats_registry()
    filter_config = filter_config or FilterConfig()
    threshold = settings.ready_score_threshold if threshold is None else threshold

    if max_companies is not None:
        companies = list(companies)[: max(0, max_companies)]

    run = DiscoveryRun.objects.create(
        run_id=uuid.uuid4().hex[:12],
        provider="ats",
        query=",".join(
            f"{c.ats_provider}:{c.ats_identifier}" for c in companies
        )[:2000],
        status="RUNNING",
    )
    per_provider: dict[str, ATSMetrics] = {}
    started = time.monotonic()

    for company in companies:
        provider_name = (company.ats_provider or "").strip().lower()
        metrics = per_provider.setdefault(
            provider_name, ATSMetrics(provider=provider_name)
        )
        if not company.enabled:
            continue
        try:
            provider = registry.get(provider_name)
        except KeyError as exc:
            logger.warning("[ats] unknown provider for %r: %s", company.name, exc)
            metrics.companies_failed += 1
            run.failures += 1
            run.save(update_fields=["failures"])
            continue

        fetch_started = time.monotonic()
        try:
            normalized_jobs = provider.discover_jobs(
                company.name, company.ats_identifier
            )
        except Exception as exc:
            metrics.companies_failed += 1
            run.failures += 1
            run.save(update_fields=["failures"])
            logger.warning(
                "[ats:%s] company %r (%r) failed: %s: %s",
                provider_name,
                company.name,
                company.ats_identifier,
                type(exc).__name__,
                exc,
            )
            # Union provider HTTP counters into run metrics.
            snapshot = provider.metrics_snapshot
            metrics.request_count += snapshot.get("request_count", 0)
            metrics.request_failures += snapshot.get("request_failures", 0)
            metrics.rate_limit_count += snapshot.get("rate_limit_count", 0)
            metrics.retry_count += snapshot.get("retry_count", 0)
            continue

        metrics.companies_processed += 1
        metrics.jobs_found += len(normalized_jobs)
        run.candidates += len(normalized_jobs)
        run.searches_attempted += 1
        run.save(update_fields=["candidates", "searches_attempted"])
        snapshot = provider.metrics_snapshot
        metrics.request_count += snapshot.get("request_count", 0)
        metrics.request_failures += snapshot.get("request_failures", 0)
        metrics.rate_limit_count += snapshot.get("rate_limit_count", 0)
        metrics.retry_count += snapshot.get("retry_count", 0)
        metrics.total_request_ms += (time.monotonic() - fetch_started) * 1000.0

        metrics_before = (metrics.jobs_inserted, metrics.jobs_deduplicated)
        saturated = queue_depth() >= max(1, settings.max_queued)
        try:
            # One transaction per company: a crash mid-batch rolls back this
            # company only; remaining companies/providers always continue.
            with transaction.atomic():
                for normalized in normalized_jobs:
                    job, created = upsert_job(
                        normalized, company, run_id=run.run_id
                    )
                    if created:
                        metrics.jobs_inserted += 1
                        run.unique_jobs += 1
                    else:
                        metrics.jobs_deduplicated += 1
                        run.duplicates += 1
                    _record_provenance(
                        job, normalized, run_id=run.run_id, provider=provider_name
                    )
                    link_cross_source_duplicates(job)
                    _apply_filter_and_score(
                        job,
                        normalized,
                        keywords=keywords or (company.name,),
                        filter_config=filter_config,
                        threshold=threshold,
                        metrics=metrics,
                        run=run,
                        promote=not saturated,
                    )
        except Exception as exc:
            metrics.jobs_inserted, metrics.jobs_deduplicated = metrics_before
            run.refresh_from_db()
            run.failures += 1
            run.save(update_fields=["failures"])
            logger.warning(
                "[ats:%s] company %r persist failed, rolled back: %s",
                provider_name,
                company.name,
                exc,
            )
            continue
        run.save(
            update_fields=["unique_jobs", "duplicates", "candidates", "searches_attempted"]
        )
        _mark_company_discovered(company)

    run.status = "COMPLETED"
    run.finished_at = _now()
    run.save()

    try:
        from apps.pacing.metrics import get_metrics

        pacing_metrics = get_metrics()
        for metrics in per_provider.values():
            pacing_metrics.increment("jobs_discovered", metrics.jobs_found)
            pacing_metrics.increment("jobs_filtered", metrics.jobs_rejected)
            if metrics.rate_limit_count:
                pacing_metrics.increment(
                    "rate_limit_events", metrics.rate_limit_count
                )
            if metrics.retry_count:
                pacing_metrics.increment("retry_count", metrics.retry_count)
    except Exception:
        pass

    elapsed = time.monotonic() - started
    summary = {name: m.to_dict() for name, m in per_provider.items()}
    logger.info(
        "[ats] discovery run=%s companies=%d elapsed=%.1fs metrics=%s",
        run.run_id,
        len(companies),
        elapsed,
        summary,
    )
    return run, per_provider


def _mark_company_discovered(company: ATSCompany) -> None:
    """Refresh ``last_discovered_at`` for DB-backed companies. Best-effort."""
    try:
        from apps.discovery.models import ATSCompany as ATSCompanyModel

        ATSCompanyModel.objects.filter(
            ats_provider=company.ats_provider,
            ats_identifier=company.ats_identifier,
        ).update(last_discovered_at=django_timezone.now())
    except Exception as exc:
        logger.debug("[ats] last_discovered_at update skipped: %s", exc)
