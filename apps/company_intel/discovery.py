"""Sighting → persistence for discovered companies.

Pure-ish service module: adapters yield sightings, this module resolves
them to the canonical ``leadgen.Company`` and writes provenance records.
Transaction-heavy orchestration lives here (never in adapters) so that
dry-run and failure handling are testable without a browser.

Execution boundary (see ``apps.company_intel.async_boundary``):

* :func:`collect_sightings` performs all source I/O (browser or file) and
  DOM parsing and returns a plain :class:`DiscoveryCollection` — no ORM.
* :func:`persist_discovery_results` performs all ORM work and is wrapped in
  :func:`run_orm_safely`, so it is safe to call from a normal sync thread,
  from a thread carrying a Playwright loop marker, or (via
  :func:`async_sync_from_adapter`) from an async orchestration context.
* :func:`sync_from_adapter` composes both phases and keeps the original
  contract used by the management command and tests.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, TypeVar

from asgiref.sync import sync_to_async
from django.db import transaction
from django.utils import timezone

from apps.company_intel.async_boundary import run_orm_safely
from apps.company_intel.models import CompanySource, CompanySourceRecord
from apps.company_intel.sources.base import (
    CompanySighting,
    CompanySourceAdapter,
    SourceError,
)
from apps.leadgen.companies import (
    company_key,
    domain_of,
    normalize_company_name,
    size_band_for,
)
from apps.leadgen.models import Company

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass
class SyncStats:
    companies_seen: int = 0
    companies_created: int = 0
    companies_updated: int = 0
    records_written: int = 0
    jobs_seen: int = 0
    jobs_ingested: int = 0
    opportunities_created: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "companies_seen": self.companies_seen,
            "companies_created": self.companies_created,
            "companies_updated": self.companies_updated,
            "records_written": self.records_written,
            "jobs_seen": self.jobs_seen,
            "jobs_ingested": self.jobs_ingested,
            "opportunities_created": self.opportunities_created,
            "errors": list(self.errors),
        }


@dataclass
class DiscoveryCollection:
    """Plain, ORM-free result of the source phase.

    Safe to pass across threads: sightings and page metadata are dataclasses
    and plain Python values only — never querysets, model instances or other
    lazy database references.
    """

    sightings: list[CompanySighting]
    page_incomplete: bool = False
    page_notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    pages_fetched: int = 1


def collect_sightings(
    adapter: CompanySourceAdapter,
    *,
    limit: int | None = None,
    fetch_details: bool = False,
) -> DiscoveryCollection:
    """Fetch and parse sightings from one adapter. Never touches the ORM."""
    page = adapter.list_directory(limit=limit)
    sightings = list(page.companies)
    errors: list[str] = []

    if fetch_details:
        hydrated = []
        for sighting in sightings:
            try:
                hydrated.append(adapter.get_company_details(sighting.source_record_id))
            except SourceError as exc:
                logger.warning(
                    "[company_intel] detail fetch failed for %s: %s",
                    sighting.source_record_id,
                    exc,
                )
                errors.append(f"details:{sighting.source_record_id}:{exc}")
                hydrated.append(sighting)
        sightings = hydrated

    return DiscoveryCollection(
        sightings=sightings,
        page_incomplete=page.incomplete,
        page_notes=list(page.notes),
        errors=errors,
        pages_fetched=page.pages_fetched,
    )


def collect_in_thread(factory: Callable[[], T]) -> T:
    """Run a browser-bound factory in a fresh worker thread.

    Playwright's sync façade cannot switch greenlets across threads, and it
    marks its own thread with a running-loop TLS marker that blocks Django's
    ORM in that thread. Keeping the entire browser session (launch → page →
    close) inside one dedicated thread leaves the caller's thread a plain
    synchronous context where the ORM works unchanged.

    The factory must return plain Python data only (e.g. a
    :class:`DiscoveryCollection`). The factory's exception is re-raised in
    the calling thread unchanged.
    """
    holder: list[tuple[bool, Any]] = []

    def _worker() -> None:
        try:
            holder.append((True, factory()))
        except BaseException as exc:  # noqa: BLE001 - re-raised in the caller
            holder.append((False, exc))

    thread = threading.Thread(
        target=_worker, name="company-intel-collect", daemon=False
    )
    thread.start()
    thread.join()
    ok, payload = holder[0]
    if not ok:
        raise payload
    return payload


def resolve_company(sighting: CompanySighting, *, write: bool = True) -> tuple[Company, bool]:
    """Find-or-create the canonical company for a sighting.

    Identity: domain of the Waas website when we have it (detail pages),
    else the directory ``website_display`` chip as a domain hint, else the
    normalized name. Never downgrades an existing richer identity.

    Returns (company, created).
    """
    domain_hint = domain_of(sighting.website) or domain_of(
        f"https://{sighting.website_display}" if sighting.website_display else None
    )
    name = (sighting.name or "").strip()
    key = company_key(name, domain_hint)
    normalized = normalize_company_name(name)

    company = Company.objects.filter(key=key).first()
    if company is None and normalized:
        company = Company.objects.filter(normalized_name=normalized).first()
    if company is None and domain_hint:
        company = Company.objects.filter(domain=domain_hint).first()
    if company is not None:
        changed = False
        if not company.website and domain_hint:
            company.website = domain_hint
            changed = True
        if not company.domain and domain_hint:
            company.domain = domain_hint
            changed = True
        if not company.industry and sighting.sectors:
            company.industry = sighting.sectors[0][:160]
            changed = True
        # Reported team size fills a gap only — never overwrites evidence.
        if (
            sighting.team_size is not None
            and company.employee_count_exact is None
            and company.employee_count_min is None
            and company.employee_count_max is None
        ):
            company.employee_count_exact = sighting.team_size
            company.size_band = size_band_for(sighting.team_size)
            company.size_confidence = "reported"
            company.size_source = "workatastartup"
            company.size_observed_at = timezone.now()
            changed = True
        if write and changed:
            company.save()
        return company, False

    company = Company(
        key=key,
        name=name or domain_hint or "Unknown company",
        normalized_name=normalized or normalize_company_name(domain_hint or "unknown"),
        website=(sighting.website or (domain_hint or "")) or None,
        domain=domain_hint,
        industry=(sighting.sectors[0] if sighting.sectors else None),
        employee_count_exact=sighting.team_size,
        size_band=size_band_for(sighting.team_size) if sighting.team_size is not None else None,
        size_confidence="reported" if sighting.team_size is not None else "unknown",
        size_source="workatastartup" if sighting.team_size is not None else None,
        size_observed_at=timezone.now() if sighting.team_size is not None else None,
        source_name="workatastartup",
        source_record_id=sighting.source_record_id,
        verification_status="unverified",
    )
    if write:
        company.save()
    return company, True


def _payload_hash(sighting: CompanySighting) -> str:
    body = json.dumps(
        {
            "id": sighting.source_record_id,
            "name": sighting.name,
            "batch": sighting.batch,
            "website_display": sighting.website_display,
            "is_hiring": sighting.is_hiring,
            "jobs": sorted(j.source_job_id for j in sighting.jobs),
        },
        sort_keys=True,
    )
    return hashlib.sha256(body.encode()).hexdigest()


def record_sighting(
    sighting: CompanySighting,
    *,
    source: CompanySource,
    company: Company,
) -> tuple[CompanySourceRecord, bool]:
    record, created = CompanySourceRecord.objects.update_or_create(
        source=source,
        source_record_id=sighting.source_record_id,
        defaults={
            "company": company,
            "profile_url": sighting.profile_url,
            "yc_slug": sighting.slug,
            "yc_batch": sighting.batch,
            "website_display": sighting.website_display,
            "is_hiring": sighting.is_hiring,
            "visible_jobs": len([j for j in sighting.jobs if (j.state or "visible") == "visible"]),
            "observed_at": timezone.now(),
            "payload_hash": _payload_hash(sighting),
            "raw_payload": {
                "batch": sighting.batch,
                "one_liner": sighting.one_liner,
                "location": sighting.location,
                "team_size": sighting.team_size,
                "stage": sighting.stage,
                "sectors": list(sighting.sectors),
                "website": sighting.website,
                "waas_id": (sighting.raw or {}).get("id"),
                "jobs": [j.source_job_id for j in sighting.jobs],
                "founders": [
                    {"name": f.name, "linkedin_url": f.linkedin_url}
                    for f in sighting.founders
                ],
            },
        },
    )
    return record, created


def persist_discovery_results(
    *,
    source: CompanySource,
    collection: DiscoveryCollection,
    dry_run: bool = False,
    ingest_jobs: bool = False,
) -> SyncStats:
    """Persist one collection of sightings. All ORM work lives here.

    Wrapped in :func:`run_orm_safely` so callers in a loop-marked thread get
    a dedicated worker thread; callers in a plain synchronous thread run
    inline with zero overhead. Transactions and idempotency are unchanged:
    one atomic transaction per company, job ingestion inside it.
    """
    return run_orm_safely(
        lambda: _persist_discovery_results(
            source=source,
            collection=collection,
            dry_run=dry_run,
            ingest_jobs=ingest_jobs,
        )
    )


def _persist_discovery_results(
    *,
    source: CompanySource,
    collection: DiscoveryCollection,
    dry_run: bool,
    ingest_jobs: bool,
) -> SyncStats:
    stats = SyncStats()
    stats.errors.extend(collection.errors)
    sightings = collection.sightings

    for sighting in sightings:
        stats.companies_seen += 1
        stats.jobs_seen += len(sighting.jobs)
        try:
            with transaction.atomic():
                company, created = resolve_company(sighting, write=not dry_run)
                if dry_run:
                    if created:
                        stats.companies_created += 1
                    else:
                        stats.companies_updated += 1
                    stats.records_written += 1
                    continue
                _, record_created = record_sighting(
                    sighting, source=source, company=company
                )
                if created:
                    stats.companies_created += 1
                else:
                    stats.companies_updated += 1
                stats.records_written += 1
                if ingest_jobs and sighting.jobs:
                    from apps.company_intel.opportunities import ingest_waas_jobs

                    job_stats = ingest_waas_jobs(
                        list(sighting.jobs),
                        company=company,
                        source=source,
                        run_id=f"ci-{source.pk}",
                    )
                    stats.jobs_ingested += job_stats.jobs_created + job_stats.jobs_updated
                    stats.opportunities_created += job_stats.opportunities_created
                    stats.errors.extend(job_stats.errors)
                logger.info(
                    "[company_intel] %s %s (batch=%s, jobs=%d)",
                    "created" if record_created else "refreshed",
                    company.name,
                    sighting.batch,
                    len(sighting.jobs),
                )
        except Exception as exc:  # one company must never stop the run
            logger.exception("[company_intel] failed to persist %s", sighting.source_record_id)
            stats.errors.append(f"persist:{sighting.source_record_id}:{exc}")

    if not dry_run:
        now = timezone.now()
        has_errors = bool(stats.errors)
        has_persistence_gap = (
            stats.companies_seen > 0 and stats.records_written < stats.companies_seen
        )
        no_usable_result = (
            stats.companies_seen == 0 and collection.page_incomplete
        )
        partial = bool(collection.page_incomplete or has_errors or has_persistence_gap)

        source.checkpoint = {
            "pages_done": collection.pages_fetched,
            "complete": not collection.page_incomplete,
            "companies_seen": stats.companies_seen,
            "records_written": stats.records_written,
            "jobs_seen": stats.jobs_seen,
            "jobs_ingested": stats.jobs_ingested,
            "partial": partial,
            "note": " | ".join(collection.page_notes),
            "last_run_at": now.isoformat(),
        }

        # A partial or failed run must not advertise HEALTHY. Record a
        # successful timestamp when at least one company record was persisted,
        # even if the overall directory result was intentionally limited.
        if stats.records_written > 0:
            source.last_success_at = now

        if no_usable_result or has_persistence_gap or has_errors:
            source.consecutive_failures += 1
            source.last_failure_at = now
            source.health_status = (
                CompanySource.HealthStatus.FAILING
                if source.consecutive_failures >= 3
                else CompanySource.HealthStatus.DEGRADED
            )
        else:
            # Health describes whether the source was successfully accessed
            # and its returned records were persisted. Completeness is tracked
            # separately in checkpoint["complete"] / checkpoint["partial"].
            source.last_success_at = now
            source.consecutive_failures = 0
            source.health_status = CompanySource.HealthStatus.HEALTHY


        source.save(
            update_fields=[
                "checkpoint",
                "last_success_at",
                "last_failure_at",
                "consecutive_failures",
                "health_status",
                "updated_at",
            ]
        )
    return stats


def sync_from_adapter(
    adapter: CompanySourceAdapter,
    *,
    source: CompanySource,
    limit: int | None = None,
    dry_run: bool = False,
    fetch_details: bool = False,
    ingest_jobs: bool = False,
) -> SyncStats:
    """Sync one directory source into leadgen.Company + provenance rows.

    Idempotent: re-running updates the same rows (keyed on
    ``(source, source_record_id)``). Safe from both plain synchronous
    threads and threads carrying a loop marker — the ORM phase is
    re-dispatched to a worker thread in the latter case.
    """
    collection = collect_sightings(adapter, limit=limit, fetch_details=fetch_details)
    return persist_discovery_results(
        source=source,
        collection=collection,
        dry_run=dry_run,
        ingest_jobs=ingest_jobs,
    )


async def async_sync_from_adapter(
    adapter: CompanySourceAdapter,
    *,
    source: CompanySource,
    limit: int | None = None,
    dry_run: bool = False,
    fetch_details: bool = False,
    ingest_jobs: bool = False,
) -> SyncStats:
    """Async entry point for async orchestration contexts.

    Runs the whole sync pipeline (collection + persistence) in asgiref's
    sync thread via ``sync_to_async`` so the event-loop thread is never
    blocked by the ORM and never carries Playwright's loop marker.
    """
    return await sync_to_async(sync_from_adapter, thread_sensitive=True)(
        adapter,
        source=source,
        limit=limit,
        dry_run=dry_run,
        fetch_details=fetch_details,
        ingest_jobs=ingest_jobs,
    )


def record_source_failure(source: CompanySource, exc: Exception) -> None:
    run_orm_safely(lambda: _record_source_failure(source, exc))


def _record_source_failure(source: CompanySource, exc: Exception) -> None:
    source.consecutive_failures += 1
    source.last_failure_at = timezone.now()
    if source.consecutive_failures >= 3:
        source.health_status = CompanySource.HealthStatus.FAILING
    else:
        source.health_status = CompanySource.HealthStatus.DEGRADED
    source.checkpoint = {
        **(source.checkpoint or {}),
        "last_error": f"{type(exc).__name__}: {exc}",
        "last_run_at": timezone.now().isoformat(),
    }
    source.save(
        update_fields=[
            "consecutive_failures",
            "last_failure_at",
            "health_status",
            "checkpoint",
            "updated_at",
        ]
    )
