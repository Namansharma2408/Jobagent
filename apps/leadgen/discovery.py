"""Discovery runner: executes a search plan and records the ledger.

The runner is the only place that talks to a source adapter.  It keeps
the two ledgers that make the run auditable:

``SearchQueryRecord``
    the registry: what was planned, with its counters and last status;
``DiscoveryLedgerEntry``
    one row per execution: counts, errors, rate-limit flag and the
    checkpoint used to resume an interrupted run.

Repeated searches never re-insert the same contacts: the import path
de-duplicates by source record id, canonical profile URL and
name+company+title, and a completed query is skipped on a resume.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from apps.leadgen.config import LeadgenConfig
from apps.leadgen.models import DiscoveryLedgerEntry, SearchQueryRecord
from apps.leadgen.queries import QueryPlanEntry, build_filters, render_query
from apps.leadgen.service import import_records, load_suppressions
from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    RateLimitedError,
    SourceError,
    SourceRestrictedError,
)


logger = logging.getLogger(__name__)


@dataclass
class RunSummary:
    queries_planned: int = 0
    queries_executed: int = 0
    queries_skipped: int = 0
    queries_failed: int = 0
    records_returned: int = 0
    new_records: int = 0
    duplicate_records: int = 0
    ineligible_records: int = 0
    review_records: int = 0
    errors: list[str] = field(default_factory=list)
    rate_limited: bool = False

    def as_dict(self) -> dict:
        return {
            "queries_planned": self.queries_planned,
            "queries_executed": self.queries_executed,
            "queries_skipped": self.queries_skipped,
            "queries_failed": self.queries_failed,
            "records_returned": self.records_returned,
            "new_records": self.new_records,
            "duplicate_records": self.duplicate_records,
            "ineligible_records": self.ineligible_records,
            "review_records": self.review_records,
            "errors": list(self.errors),
            "rate_limited": self.rate_limited,
        }


def register_query(
    entry: QueryPlanEntry,
    *,
    source_name: str,
    dialect: str = "plain",
) -> SearchQueryRecord:
    """Create (or fetch) the registry row of a planned query."""
    query_text = render_query(entry)
    filters = entry.filters or build_filters(entry)
    record, _ = SearchQueryRecord.objects.get_or_create(
        source_name=source_name,
        persona=entry.persona,
        country=entry.country or "",
        industry=entry.industry or "",
        size_band=entry.size_band or "",
        query_text=query_text,
        defaults={
            "region": entry.region or "",
            "seniority": entry.seniority or "",
            "query_dialect": dialect,
            "filters": filters,
            "status": "planned",
        },
    )
    return record


def run_search_plan(
    *,
    adapter: ContactSourceAdapter,
    entries: list[QueryPlanEntry],
    config: LeadgenConfig | None = None,
    dry_run: bool = False,
    resume: bool = False,
    limit: int | None = None,
    sleep: callable = time.sleep,
) -> RunSummary:
    """Execute the plan against one source and record the ledger."""
    config = config or LeadgenConfig()
    summary = RunSummary(queries_planned=len(entries))
    suppressions = load_suppressions()

    for entry in entries:
        if limit is not None and summary.queries_executed >= limit:
            break
        query_record = register_query(
            entry, source_name=adapter.name, dialect=adapter.dialect
        )

        if resume and query_record.status == "completed" and query_record.run_count:
            summary.queries_skipped += 1
            continue

        if dry_run:
            summary.queries_executed += 1
            query_record.status = "planned"
            query_record.save(update_fields=["status"])
            continue

        started = time.monotonic()
        ledger = DiscoveryLedgerEntry(
            query=query_record,
            source_name=adapter.name,
            status="running",
        )
        ledger.save()

        try:
            result = adapter.fetch(entry)
        except SourceRestrictedError as exc:
            ledger.status = "blocked"
            ledger.errors = [str(exc)]
            ledger.save(update_fields=["status", "errors"])
            query_record.status = "blocked"
            query_record.notes = str(exc)
            query_record.save(update_fields=["status", "notes"])
            summary.queries_failed += 1
            summary.errors.append(f"{query_record.query_id}: {exc}")
            continue
        except RateLimitedError as exc:
            ledger.status = "rate_limited"
            ledger.errors = [str(exc)]
            ledger.rate_limited = True
            ledger.save(update_fields=["status", "errors", "rate_limited"])
            query_record.status = "failed"
            query_record.save(update_fields=["status"])
            summary.queries_failed += 1
            summary.rate_limited = True
            summary.errors.append(f"{query_record.query_id}: {exc}")
            continue
        except SourceError as exc:
            ledger.status = "failed"
            ledger.errors = [str(exc)]
            ledger.save(update_fields=["status", "errors"])
            query_record.status = "failed"
            query_record.save(update_fields=["status"])
            summary.queries_failed += 1
            summary.errors.append(f"{query_record.query_id}: {exc}")
            continue

        import_result = import_records(
            result.records, config=config, suppressions=suppressions
        )
        counters = import_result.summary

        ledger.status = "completed"
        ledger.records_returned = result.returned
        ledger.new_records = counters.created
        ledger.duplicate_records = max(
            0, result.returned - counters.created - counters.rejected - counters.review
        )
        ledger.ineligible_records = counters.rejected
        ledger.review_records = counters.review
        ledger.errors = list(result.errors) + list(counters.errors)
        ledger.checkpoint = result.checkpoint or {}
        ledger.duration_ms = int((time.monotonic() - started) * 1000)
        ledger.save()

        query_record.status = "completed"
        query_record.last_run_at = datetime.now(timezone.utc)
        query_record.run_count += 1
        query_record.records_returned += result.returned
        query_record.new_records += counters.created
        query_record.duplicate_records += ledger.duplicate_records
        query_record.ineligible_records += counters.rejected
        query_record.review_records += counters.review
        query_record.save()

        summary.queries_executed += 1
        summary.records_returned += result.returned
        summary.new_records += counters.created
        summary.duplicate_records += ledger.duplicate_records
        summary.ineligible_records += counters.rejected
        summary.review_records += counters.review
        summary.errors.extend(counters.errors)

    return summary


def resume_state(ledger_entry: DiscoveryLedgerEntry) -> dict:
    """The resume state of an interrupted execution."""
    return dict(ledger_entry.checkpoint or {})
