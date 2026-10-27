"""The acquisition pipeline: bounded, resumable, auditable collection.

The pipeline is the only path that turns provider data into database
rows.  It is deliberately explicit about every step, because a run that
cannot explain itself is indistinguishable from a run that silently did
nothing:

1. create (or resume) a discovery job;
2. record the source, the query, the geography, the persona and the
   company-size band;
3. fetch **one page** from the authorized provider;
4. normalize the provider payload into canonical records;
5. persist the raw provenance and the normalized record;
6. validate the required fields;
7. resolve the employer;
8. apply the company-size eligibility gate;
9. deduplicate;
10. classify the persona;
11. calculate the lead score;
12. save the contact and the review items;
13. update the counters and the checkpoint;
14. stop when the target, the budget or the plan says so;
15. export and report (done by the CLI, not here).

Every run is bounded.  The budget (records, requests, credits, wall
clock) and the target (unique *eligible* contacts, not raw results) are
hard stops; nothing is fetched after they are reached.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from django.db import transaction
from django.db.models import Count, Q

from apps.leadgen.config import LeadgenConfig
from apps.leadgen.discovery import register_query
from apps.leadgen.models import (
    PERSONA_TIER_A,
    Contact,
    ContactSourceRecord,
    DiscoveryLedgerEntry,
    ReviewItem,
    SearchQueryRecord,
)
from apps.leadgen.queries import QueryPlanEntry, build_filters
from apps.leadgen.service import (
    deduplicate_contacts,
    propagate_company_facts,
    import_records,
    load_suppressions,
    score_contacts,
    upsert_company_record,
)
from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    RateLimitedError,
    SourceAccessDeniedError,
    SourceBlockedError,
    SourceError,
    SourceProtocolError,
    SourceRestrictedError,
    UnauthorizedAccessError,
)


logger = logging.getLogger(__name__)

#: Persona marker used by the company-discovery jobs.
COMPANY_JOB_PERSONA = "company_discovery"

#: Stop reasons (reported in the ledger and in the command output).
STOP_TARGET = "target_reached"
STOP_BUDGET = "budget_exhausted"
STOP_PLAN = "plan_exhausted"
STOP_DRY_RUN = "dry_run"
STOP_ERROR = "error"


@dataclass
class AcquisitionBudget:
    """Hard limits for a single acquisition run."""

    #: Maximum number of provider records imported in this run.
    max_records: int | None = None
    #: Maximum number of HTTP requests in this run.
    max_requests: int | None = None
    #: Maximum number of provider credits in this run.
    max_credits: int | None = None
    #: Maximum wall-clock seconds in this run.
    max_seconds: int | None = None
    #: Maximum number of provider pages in this run.
    max_pages: int | None = None

    def as_dict(self) -> dict:
        return {
            "max_records": self.max_records,
            "max_requests": self.max_requests,
            "max_credits": self.max_credits,
            "max_seconds": self.max_seconds,
            "max_pages": self.max_pages,
        }


@dataclass
class AcquisitionResult:
    """What one acquisition run actually did."""

    stage: str = ""
    source_name: str = ""
    jobs_planned: int = 0
    jobs_executed: int = 0
    jobs_completed: int = 0
    jobs_skipped: int = 0
    jobs_failed: int = 0
    pages_fetched: int = 0
    records_fetched: int = 0
    contacts_created: int = 0
    contacts_updated: int = 0
    duplicates: int = 0
    rejected: int = 0
    review: int = 0
    companies_created: int = 0
    companies_updated: int = 0
    credits_used: int = 0
    requests_made: int = 0
    eligible: int = 0
    stopped_reason: str = ""
    errors: list[str] = field(default_factory=list)
    rate_limited: bool = False

    def as_dict(self) -> dict:
        return {
            "stage": self.stage,
            "source_name": self.source_name,
            "jobs_planned": self.jobs_planned,
            "jobs_executed": self.jobs_executed,
            "jobs_completed": self.jobs_completed,
            "jobs_skipped": self.jobs_skipped,
            "jobs_failed": self.jobs_failed,
            "pages_fetched": self.pages_fetched,
            "records_fetched": self.records_fetched,
            "contacts_created": self.contacts_created,
            "contacts_updated": self.contacts_updated,
            "duplicates": self.duplicates,
            "rejected": self.rejected,
            "review": self.review,
            "companies_created": self.companies_created,
            "companies_updated": self.companies_updated,
            "credits_used": self.credits_used,
            "requests_made": self.requests_made,
            "eligible": self.eligible,
            "stopped_reason": self.stopped_reason,
            "errors": list(self.errors[:50]),
            "error_count": len(self.errors),
            "rate_limited": self.rate_limited,
        }


class BudgetExhausted(Exception):
    """Raised internally when a budget limit is reached."""


def eligible_count(config: LeadgenConfig) -> int:
    """Number of unique contacts that pass every hard eligibility gate."""
    return Contact.objects.eligible(
        min_employees=config.min_employees, max_employees=config.max_employees
    ).count()


def _deadline_exceeded(started: float, budget: AcquisitionBudget) -> bool:
    if budget.max_seconds is None:
        return False
    return (time.monotonic() - started) >= budget.max_seconds


def check_database_integrity() -> dict:
    """Check the database after a batch.

    Uses SQLite's ``quick_check`` (a fast structural check) and the
    foreign-key check.  A failure is reported, never swallowed.
    """
    from django.db import connection

    result = {"ok": True, "quick_check": "", "foreign_key_violations": 0}
    try:
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA quick_check")
            row = cursor.fetchone()
            result["quick_check"] = str(row[0]) if row else ""
            if result["quick_check"].lower() not in ("ok", ""):
                result["ok"] = False
            cursor.execute("PRAGMA foreign_key_check")
            result["foreign_key_violations"] = len(cursor.fetchall())
            if result["foreign_key_violations"]:
                result["ok"] = False
    except Exception as exc:  # pragma: no cover - non-SQLite backends
        result["ok"] = False
        result["error"] = str(exc)
    return result


def _record_ledger(
    ledger: DiscoveryLedgerEntry,
    *,
    status: str,
    result: AcquisitionResult,
    checkpoint: dict | None = None,
    errors: list[str] | None = None,
    duration_ms: int = 0,
    counters: dict[str, int] | None = None,
    metrics: dict[str, int] | None = None,
) -> None:
    """Write one execution to the ledger.

    ``counters`` holds the numbers of **this** execution.  Without it
    the run totals are written, which are cumulative and therefore
    misleading in a ledger that holds one row per execution.

    ``metrics`` holds the discovery metrics of this execution (the
    requests, the pages, the raw URLs, the valid profile URLs, the
    unique profiles, the named profiles, the relevant roles, the
    resolved employers and the verified company sizes).
    """
    values = counters or {}
    ledger.status = status
    ledger.records_returned = values.get("records_fetched", result.records_fetched)
    ledger.new_records = values.get("contacts_created", result.contacts_created)
    ledger.duplicate_records = values.get("duplicates", result.duplicates)
    ledger.ineligible_records = values.get("rejected", result.rejected)
    ledger.review_records = values.get("review", result.review)
    ledger.errors = list(errors or result.errors)
    ledger.rate_limited = result.rate_limited
    ledger.pages_fetched = values.get("pages_fetched", result.pages_fetched)
    ledger.requests_made = values.get("requests_made", result.requests_made)
    ledger.credits_used = values.get("credits_used", result.credits_used)
    ledger.duration_ms = duration_ms
    if metrics:
        ledger.metrics = dict(metrics)
    if checkpoint is not None:
        ledger.checkpoint = checkpoint
    ledger.save()


def _snapshot(result: AcquisitionResult) -> dict[str, int]:
    """The run counters, so a per-execution delta can be computed."""
    return {
        "records_fetched": result.records_fetched,
        "contacts_created": result.contacts_created,
        "contacts_updated": result.contacts_updated,
        "duplicates": result.duplicates,
        "rejected": result.rejected,
        "review": result.review,
        "pages_fetched": result.pages_fetched,
        "requests_made": result.requests_made,
        "credits_used": result.credits_used,
    }


def _delta(before: dict[str, int], result: AcquisitionResult) -> dict[str, int]:
    """The counters of one execution (the difference to the snapshot)."""
    after = _snapshot(result)
    return {key: after[key] - before.get(key, 0) for key in after}


def _adapter_metrics(adapter: ContactSourceAdapter) -> dict[str, int]:
    """The discovery metrics the adapter published (empty when it has none)."""
    snapshot = getattr(adapter, "metrics_snapshot", None)
    if snapshot is None:
        return {}
    try:
        return {str(key): int(value) for key, value in dict(snapshot()).items()}
    except Exception:  # pragma: no cover - defensive
        return {}


def _metrics_delta(
    before: dict[str, int], after: dict[str, int]
) -> dict[str, int]:
    """The metrics of one execution (the difference to the snapshot)."""
    delta: dict[str, int] = {}
    for key, value in after.items():
        previous = int(before.get(key, 0) or 0)
        delta[key] = int(value) - previous
    for key, value in before.items():
        delta.setdefault(key, -int(value))
    return {key: value for key, value in delta.items() if value}


def _company_job_record(
    entry: QueryPlanEntry,
    *,
    source_name: str,
    dialect: str,
    adapter: ContactSourceAdapter | None = None,
) -> SearchQueryRecord:
    """Register (or fetch) the job row of a company-discovery query."""
    query_text = f"companies {entry.country or '*'} {entry.size_band or '*'}"
    if adapter is not None:
        try:
            rendered = adapter.build_search_query(entry)
        except Exception:  # pragma: no cover - defensive
            rendered = ""
        if rendered:
            query_text = rendered
    record, _ = SearchQueryRecord.objects.get_or_create(
        source_name=source_name,
        persona=COMPANY_JOB_PERSONA,
        country=entry.country or "",
        industry=entry.industry or "",
        size_band=entry.size_band or "",
        query_text=query_text,
        defaults={
            "region": entry.region or "",
            "query_dialect": dialect,
            "filters": build_filters(entry),
            "status": "planned",
        },
    )
    return record


# ---------------------------------------------------------------------------
# Company discovery stage
# ---------------------------------------------------------------------------


def run_company_stage(
    *,
    adapter: ContactSourceAdapter,
    entries: list[QueryPlanEntry],
    config: LeadgenConfig,
    budget: AcquisitionBudget | None = None,
    target: int = 0,
    resume: bool = False,
    dry_run: bool = False,
) -> AcquisitionResult:
    """Discover employers and persist them with their size evidence."""
    budget = budget or AcquisitionBudget()
    result = AcquisitionResult(stage="companies", source_name=adapter.name)
    result.jobs_planned = len(entries)
    started = time.monotonic()
    suppressions = load_suppressions()

    for entry in entries:
        job = _company_job_record(
            entry, source_name=adapter.name, dialect=adapter.dialect, adapter=adapter
        )
        if resume and job.status == "completed" and job.run_count:
            result.jobs_skipped += 1
            continue
        if dry_run:
            result.jobs_executed += 1
            continue

        ledger = DiscoveryLedgerEntry(
            query=job, source_name=adapter.name, status="running"
        )
        ledger.save()
        job_status = "completed"
        job_errors: list[str] = []
        before = _snapshot(result)
        metrics_before = _adapter_metrics(adapter)
        #: The observed facts of an access refusal (host, status,
        #: category) - recorded with the job so the report can state
        #: exactly what the source answered.
        refusal: dict = {}
        page = int((job.checkpoint or {}).get("page", 1)) if resume else 1
        job_started = time.monotonic()

        while True:
            if _deadline_exceeded(started, budget):
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if budget.max_requests is not None and result.requests_made >= budget.max_requests:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if budget.max_pages is not None and result.pages_fetched >= budget.max_pages:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if budget.max_records is not None and result.records_fetched >= budget.max_records:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break

            try:
                fetched = adapter.fetch_companies_page(entry, page=page)
            except SourceBlockedError as exc:
                job_status = "blocked"
                refusal.update(getattr(exc, "facts", {}) or {})
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceAccessDeniedError as exc:
                job_status = "protected"
                refusal.update(getattr(exc, "facts", {}) or {})
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceRestrictedError as exc:
                job_status = "blocked"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except UnauthorizedAccessError as exc:
                job_status = "failed"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except RateLimitedError as exc:
                job_status = "rate_limited"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.rate_limited = True
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceProtocolError as exc:
                job_status = "failed"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceError as exc:
                job_status = "failed"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break

            result.pages_fetched += fetched.pages_fetched
            records = fetched.company_records
            truncated = False
            if budget.max_records is not None:
                remaining = budget.max_records - result.records_fetched
                if len(records) > remaining:
                    records = records[: max(0, remaining)]
                    truncated = True
            result.records_fetched += len(records)
            # One page is one provider request.
            result.requests_made += fetched.pages_fetched
            result.requests_made = max(
                result.requests_made, getattr(adapter, "requests_made", 0)
            )
            result.credits_used = max(
                result.credits_used, getattr(adapter, "credits_used", 0)
            )

            created = 0
            updated = 0
            with transaction.atomic():
                for record in records:
                    _company, was_created = upsert_company_record(record)
                    if was_created:
                        created += 1
                    else:
                        updated += 1
            result.companies_created += created
            result.companies_updated += updated

            checkpoint = dict(fetched.checkpoint or {})
            checkpoint["page"] = page + 1
            if refusal:
                checkpoint["refusal"] = refusal
            job.checkpoint = checkpoint
            job.credits_used = result.credits_used
            job.save(update_fields=["checkpoint", "credits_used", "status"])

            integrity = check_database_integrity()
            if not integrity.get("ok", True):
                job_errors.append(f"database integrity check failed: {integrity}")
                job_status = "failed"
                result.errors.append(f"{job.query_id}: database integrity check failed")
                result.jobs_failed += 1
                break

            if truncated:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if fetched.done:
                # The source says it has nothing left for this query.
                break
            if len(records) < adapter.page_size_for(entry):
                break
            page += 1

        job.status = job_status
        job.last_run_at = datetime.now(timezone.utc)
        job.run_count += 1
        if refusal:
            # The observed facts of the refusal stay with the job.
            job.checkpoint = {**(job.checkpoint or {}), "refusal": refusal}
        job.save(update_fields=["status", "last_run_at", "run_count", "checkpoint"])
        _record_ledger(
            ledger,
            status=job_status,
            result=result,
            checkpoint=job.checkpoint,
            errors=job_errors,
            duration_ms=int((time.monotonic() - job_started) * 1000),
            counters=_delta(before, result),
            metrics=_metrics_delta(metrics_before, _adapter_metrics(adapter)),
        )
        result.jobs_executed += 1
        if job_status == "completed":
            result.jobs_completed += 1

        if result.stopped_reason:
            break

    if not result.stopped_reason:
        result.stopped_reason = STOP_PLAN if not dry_run else STOP_DRY_RUN
    result.eligible = eligible_count(config)
    _ = suppressions  # suppression applies to contacts, not to employers
    return result


# ---------------------------------------------------------------------------
# People stage
# ---------------------------------------------------------------------------


def run_people_stage(
    *,
    adapter: ContactSourceAdapter,
    entries: list[QueryPlanEntry],
    config: LeadgenConfig,
    budget: AcquisitionBudget | None = None,
    target: int = 0,
    resume: bool = False,
    dry_run: bool = False,
) -> AcquisitionResult:
    """Discover people and persist them as contacts."""
    budget = budget or AcquisitionBudget()
    result = AcquisitionResult(stage="people", source_name=adapter.name)
    result.jobs_planned = len(entries)
    started = time.monotonic()
    suppressions = load_suppressions()

    for entry in entries:
        job = register_query(entry, source_name=adapter.name, dialect=adapter.dialect)
        if resume and job.status == "completed" and job.run_count:
            result.jobs_skipped += 1
            continue
        if dry_run:
            result.jobs_executed += 1
            continue

        ledger = DiscoveryLedgerEntry(
            query=job, source_name=adapter.name, status="running"
        )
        ledger.save()
        job_status = "completed"
        job_errors: list[str] = []
        before = _snapshot(result)
        metrics_before = _adapter_metrics(adapter)
        #: The observed facts of an access refusal (host, status,
        #: category) - recorded with the job so the report can state
        #: exactly what the source answered.
        refusal: dict = {}
        page = int((job.checkpoint or {}).get("page", 1)) if resume else 1
        job_started = time.monotonic()

        while True:
            if _deadline_exceeded(started, budget):
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if budget.max_requests is not None and result.requests_made >= budget.max_requests:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if budget.max_pages is not None and result.pages_fetched >= budget.max_pages:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if budget.max_records is not None and result.records_fetched >= budget.max_records:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break

            try:
                fetched = adapter.fetch_people_page(entry, page=page)
            except SourceBlockedError as exc:
                job_status = "blocked"
                refusal.update(getattr(exc, "facts", {}) or {})
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceAccessDeniedError as exc:
                job_status = "protected"
                refusal.update(getattr(exc, "facts", {}) or {})
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceRestrictedError as exc:
                job_status = "blocked"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except UnauthorizedAccessError as exc:
                job_status = "failed"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except RateLimitedError as exc:
                job_status = "rate_limited"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.rate_limited = True
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceProtocolError as exc:
                job_status = "failed"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break
            except SourceError as exc:
                job_status = "failed"
                job_errors.append(str(exc))
                result.jobs_failed += 1
                result.errors.append(f"{job.query_id}: {exc}")
                break

            result.pages_fetched += fetched.pages_fetched
            records = fetched.records
            truncated = False
            if budget.max_records is not None:
                remaining = budget.max_records - result.records_fetched
                if len(records) > remaining:
                    records = records[: max(0, remaining)]
                    truncated = True
            result.records_fetched += len(records)
            # One page is one provider request.
            result.requests_made += fetched.pages_fetched
            result.requests_made = max(
                result.requests_made, getattr(adapter, "requests_made", 0)
            )
            result.credits_used = max(
                result.credits_used, getattr(adapter, "credits_used", 0)
            )

            import_result = import_records(
                records, config=config, suppressions=suppressions
            )
            counters = import_result.summary
            result.contacts_created += counters.created
            result.contacts_updated += counters.updated
            result.rejected += counters.rejected
            result.review += counters.review
            result.duplicates += max(
                0,
                counters.received - counters.created - counters.updated,
            )
            result.errors.extend(counters.errors)

            # Deduplicate and score the batch that was just written.
            batch = import_result.contacts
            if batch:
                deduplicate_contacts(batch)
                score_contacts(batch, config=config)

            checkpoint = dict(fetched.checkpoint or {})
            checkpoint["page"] = page + 1
            if refusal:
                checkpoint["refusal"] = refusal
            job.checkpoint = checkpoint
            job.credits_used = result.credits_used
            job.save(update_fields=["checkpoint", "credits_used", "status"])

            integrity = check_database_integrity()
            if not integrity.get("ok", True):
                job_errors.append(f"database integrity check failed: {integrity}")
                job_status = "failed"
                result.errors.append(f"{job.query_id}: database integrity check failed")
                result.jobs_failed += 1
                break

            result.eligible = eligible_count(config)
            if target and result.eligible >= target:
                job_status = "completed"
                result.stopped_reason = STOP_TARGET
                break
            if truncated:
                job_status = "partial"
                result.stopped_reason = STOP_BUDGET
                break
            if fetched.done:
                # The source says it has nothing left for this query.
                break
            if len(records) < adapter.page_size_for(entry):
                break
            page += 1

        job.status = job_status
        job.last_run_at = datetime.now(timezone.utc)
        job.run_count += 1
        # The registry row counts **this** execution, not the run total.
        job.records_returned += _delta(before, result)["records_fetched"]
        job.save(update_fields=["status", "last_run_at", "run_count", "records_returned"])
        _record_ledger(
            ledger,
            status=job_status,
            result=result,
            checkpoint=job.checkpoint,
            errors=job_errors,
            duration_ms=int((time.monotonic() - job_started) * 1000),
            counters=_delta(before, result),
            metrics=_metrics_delta(metrics_before, _adapter_metrics(adapter)),
        )
        result.jobs_executed += 1
        if job_status == "completed":
            result.jobs_completed += 1

        if result.stopped_reason:
            break

    if not result.stopped_reason:
        result.stopped_reason = STOP_PLAN if not dry_run else STOP_DRY_RUN
    result.eligible = eligible_count(config)
    return result


# ---------------------------------------------------------------------------
# Enrichment stage
# ---------------------------------------------------------------------------


def run_enrichment_stage(
    *,
    adapter: ContactSourceAdapter,
    config: LeadgenConfig,
    budget: AcquisitionBudget | None = None,
    limit: int | None = None,
    dry_run: bool = False,
) -> AcquisitionResult:
    """Enrich the contacts of this source that are still incomplete.

    A contact needs enrichment when it has no professional profile URL
    or when its name came back masked.  Enrichment is credit-budgeted:
    the provider charges one credit per record.
    """
    budget = budget or AcquisitionBudget()
    result = AcquisitionResult(stage="enrich", source_name=adapter.name)
    started = time.monotonic()

    from django.db.models import Q

    candidates = list(
        Contact.objects.filter(source_name=adapter.name)
        .filter(Q(linkedin_profile_url="") | Q(linkedin_profile_url__isnull=True))
        .order_by("first_discovered_at")
    )
    masked = list(
        Contact.objects.filter(source_name=adapter.name, name_obfuscated=True)
        .exclude(pk__in=[contact.pk for contact in candidates])
        .order_by("first_discovered_at")
    )
    candidates.extend(masked)
    if limit:
        candidates = candidates[:limit]
    result.jobs_planned = len(candidates)

    if dry_run:
        result.stopped_reason = STOP_DRY_RUN
        result.jobs_executed = len(candidates)
        return result

    suppressions = load_suppressions()

    ledger = DiscoveryLedgerEntry(
        source_name=adapter.name, status="running", checkpoint={"stage": "enrich"}
    )
    ledger.save()

    for contact in candidates:
        if _deadline_exceeded(started, budget):
            result.stopped_reason = STOP_BUDGET
            break
        if budget.max_credits is not None and result.credits_used >= budget.max_credits:
            result.stopped_reason = STOP_BUDGET
            break
        if budget.max_requests is not None and result.requests_made >= budget.max_requests:
            result.stopped_reason = STOP_BUDGET
            break
        person_id = contact.source_record_id
        if not person_id:
            continue
        try:
            record = adapter.enrich_person(person_id)
        except UnauthorizedAccessError as exc:
            result.errors.append(f"{contact.contact_id}: {exc}")
            result.jobs_failed += 1
            break
        except RateLimitedError as exc:
            result.rate_limited = True
            result.errors.append(f"{contact.contact_id}: {exc}")
            result.jobs_failed += 1
            break
        except SourceProtocolError as exc:
            result.errors.append(f"{contact.contact_id}: {exc}")
            result.jobs_failed += 1
            continue
        except SourceError as exc:
            result.errors.append(f"{contact.contact_id}: {exc}")
            result.jobs_failed += 1
            continue

        # One enrichment call is one request; a metered source also
        # spends its own credit.
        result.requests_made += 1
        result.credits_used += int(getattr(adapter, "credit_cost_per_record", 0) or 0)
        result.requests_made = max(
            result.requests_made, getattr(adapter, "requests_made", 0)
        )
        result.credits_used = max(
            result.credits_used, getattr(adapter, "credits_used", 0)
        )
        result.records_fetched += 1
        if record is None:
            continue

        import_result = import_records(
            [record], config=config, suppressions=suppressions
        )
        counters = import_result.summary
        result.contacts_created += counters.created
        result.contacts_updated += counters.updated
        result.rejected += counters.rejected
        result.review += counters.review
        result.errors.extend(counters.errors)

        # The enrichment gave us the real identity: drop the mask.
        refreshed = Contact.objects.filter(pk=contact.pk).first()
        if refreshed is not None and record.full_name and not record.name_obfuscated:
            refreshed.name_obfuscated = False
            refreshed.save(update_fields=["name_obfuscated", "updated_at"])

        result.jobs_executed += 1

    if not result.stopped_reason:
        result.stopped_reason = STOP_PLAN

    integrity = check_database_integrity()
    if not integrity.get("ok", True):
        result.errors.append(f"database integrity check failed: {integrity}")

    _record_ledger(
        ledger,
        status="completed" if not result.jobs_failed else "partial",
        result=result,
        checkpoint={"stage": "enrich"},
        duration_ms=int((time.monotonic() - started) * 1000),
    )
    result.eligible = eligible_count(config)
    return result


# ---------------------------------------------------------------------------
# Company size enrichment stage
# ---------------------------------------------------------------------------


def run_company_enrichment_stage(
    *,
    adapter: ContactSourceAdapter,
    config: LeadgenConfig,
    budget: AcquisitionBudget | None = None,
    limit: int | None = None,
    dry_run: bool = False,
) -> AcquisitionResult:
    """Fill in the employee count of the companies that have none.

    A contact whose employer's size is unknown is not eligible.  This
    stage asks the provider for that one missing fact and propagates it
    to the contacts of the company.  The provider charges one credit per
    company, so the stage is credit-budgeted.
    """
    budget = budget or AcquisitionBudget()
    result = AcquisitionResult(stage="company_enrich", source_name=adapter.name)
    started = time.monotonic()

    from apps.leadgen.models import Company

    # The employers that already have contacts come first: their size is
    # what decides whether those contacts are eligible.
    queryset = (
        Company.objects.filter(size_confidence="unknown")
        .exclude(name="")
        .exclude(Q(website="", linkedin_url="", name="Unknown company"))
        .annotate(contact_count=Count("contacts"))
        .order_by("-contact_count", "name")
    )
    candidates = list(queryset)
    if limit:
        candidates = candidates[:limit]
    result.jobs_planned = len(candidates)

    if dry_run:
        result.stopped_reason = STOP_DRY_RUN
        result.jobs_executed = len(candidates)
        return result

    ledger = DiscoveryLedgerEntry(
        source_name=adapter.name,
        status="running",
        checkpoint={"stage": "company_enrich"},
    )
    ledger.save()

    for company in candidates:
        if _deadline_exceeded(started, budget):
            result.stopped_reason = STOP_BUDGET
            break
        if budget.max_credits is not None and result.credits_used >= budget.max_credits:
            result.stopped_reason = STOP_BUDGET
            break
        if budget.max_requests is not None and result.requests_made >= budget.max_requests:
            result.stopped_reason = STOP_BUDGET
            break

        domain = company.domain or ""
        linkedin_url = company.linkedin_url or ""
        try:
            record = adapter.enrich_organization(
                domain or None,
                linkedin_url=linkedin_url or None,
                name=company.name,
            )
        except UnauthorizedAccessError as exc:
            result.errors.append(f"{company.company_id}: {exc}")
            result.jobs_failed += 1
            break
        except RateLimitedError as exc:
            result.rate_limited = True
            result.errors.append(f"{company.company_id}: {exc}")
            result.jobs_failed += 1
            break
        except SourceProtocolError as exc:
            result.errors.append(f"{company.company_id}: {exc}")
            result.jobs_failed += 1
            continue
        except SourceError as exc:
            result.errors.append(f"{company.company_id}: {exc}")
            result.jobs_failed += 1
            continue

        result.requests_made += 1
        result.credits_used += int(getattr(adapter, "credit_cost_per_record", 0) or 0)
        result.requests_made = max(result.requests_made, getattr(adapter, "requests_made", 0))
        result.credits_used = max(result.credits_used, getattr(adapter, "credits_used", 0))
        result.records_fetched += 1
        if record is None:
            continue

        with transaction.atomic():
            refreshed, created = upsert_company_record(record)
            propagate_company_facts(refreshed)
        result.companies_created += int(created)
        result.companies_updated += int(not created)
        result.jobs_executed += 1

    if not result.stopped_reason:
        result.stopped_reason = STOP_PLAN

    integrity = check_database_integrity()
    if not integrity.get("ok", True):
        result.errors.append(f"database integrity check failed: {integrity}")

    _record_ledger(
        ledger,
        status="completed" if not result.jobs_failed else "partial",
        result=result,
        checkpoint={"stage": "company_enrich"},
        duration_ms=int((time.monotonic() - started) * 1000),
    )
    result.eligible = eligible_count(config)
    return result


# ---------------------------------------------------------------------------
# Plan construction
# ---------------------------------------------------------------------------


def build_people_plan(
    *,
    personas: list[str],
    countries: list[str],
    region_of: dict[str, str],
    size_bands: list[str],
    industries: list[str] | None = None,
    max_queries: int | None = None,
    dialect: str = "plain",
    company_sites: list[dict] | None = None,
) -> list[QueryPlanEntry]:
    """Build the people-search plan.

    Two shapes are possible:

    ``company_sites``
        One entry per company whose **own public site** is harvested for
        the profile links it publishes.  The entry carries the company
        website in its filters, and the channel is marked explicitly.

    otherwise
        The persona x country x size-band matrix, rendered in the
        dialect of the source.
    """
    from apps.leadgen.queries import (
        LANGUAGE_BY_COUNTRY,
        TITLE_FAMILIES,
    )

    entries: list[QueryPlanEntry] = []

    if company_sites:
        for site in company_sites:
            name = str(site.get("name") or "").strip()
            website = str(site.get("website") or "").strip()
            if not name:
                continue
            entry = QueryPlanEntry(
                persona=str(site.get("persona") or PERSONA_TIER_A),
                title_group=(name,),
                country=site.get("country") or None,
                region=site.get("region") or None,
                dialect=dialect,
            )
            entry.filters = {
                "channel": "company_site",
                "company_name": name,
                "company_website": website,
                "team_pages": list(site.get("team_pages") or []),
                "max_pages": int(site.get("max_pages") or 6),
            }
            entry.dimensions = ("company_site",)
            entries.append(entry)
            if max_queries is not None and len(entries) >= max_queries:
                return entries
        return entries

    for persona in personas:
        for group in TITLE_FAMILIES.get(persona, ()):
            for industry in industries or [None]:
                for country in countries or [None]:
                    for band in size_bands or [None]:
                        entry = QueryPlanEntry(
                            persona=persona,
                            title_group=group,
                            country=country,
                            region=region_of.get(country or ""),
                            size_band=band,
                            industry=industry,
                            dialect=dialect,
                        )
                        entry.filters = build_filters(entry)
                        entry.filters["current_title"] = list(group)
                        if country:
                            entry.filters["location"] = country
                        if band:
                            entry.filters["company_size"] = band
                        if industry:
                            entry.filters["industry"] = industry
                        # The local wording of the titles (see
                        # ``queries.localized_titles``) widens the matrix
                        # beyond the English-speaking world.
                        entry.filters["language"] = LANGUAGE_BY_COUNTRY.get(
                            country or "", ""
                        )
                        entries.append(entry)
                        if max_queries is not None and len(entries) >= max_queries:
                            return entries
    return entries


def build_company_plan(
    *,
    countries: list[str],
    region_of: dict[str, str],
    size_bands: list[str],
    max_queries: int | None = None,
    dialect: str = "plain",
) -> list[QueryPlanEntry]:
    """Build the company-search plan (country x size band)."""
    entries: list[QueryPlanEntry] = []
    for country in countries or [None]:
        for band in size_bands or [None]:
            entry = QueryPlanEntry(
                persona=COMPANY_JOB_PERSONA,
                title_group=("company",),
                country=country,
                region=region_of.get(country or ""),
                size_band=band,
                dialect=dialect,
            )
            entry.filters = build_filters(entry)
            entry.filters["site"] = "linkedin.com/company/"
            if country:
                entry.filters["location"] = country
            if band:
                entry.filters["company_size"] = band
            entries.append(entry)
            if max_queries is not None and len(entries) >= max_queries:
                return entries
    return entries


def review_queue_size() -> int:
    """Number of open review items."""
    return ReviewItem.objects.filter(status="open").count()


def provenance_count() -> int:
    """Number of stored provenance rows."""
    return ContactSourceRecord.objects.count()
