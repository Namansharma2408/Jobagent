"""Persistence of discovered profiles.

The discovery worker stores everything in the **existing** lead
generation database (``apps.leadgen``): no second store is created.

* ``Contact`` - one row per person, keyed by the canonical profile URL
  (the leadgen dedup hierarchy merges a new sighting into the existing
  row instead of creating a duplicate);
* ``ContactSourceRecord`` - the provenance of every sighting;
* ``SearchQueryRecord`` - the registry of planned queries with their
  counters, their error category and their checkpoint;
* ``DiscoveryLedgerEntry`` - one row per execution, with the metrics of
  that execution;
* ``ReviewItem`` - records that need a human decision.

Upserts are idempotent and never overwrite a good value with an empty
one.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone

from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
    PERSONA_UNCLASSIFIED,
    Contact,
    ContactSourceRecord,
    DiscoveryLedgerEntry,
    ReviewItem,
    SearchQueryRecord,
)
from apps.leadgen.service import upsert_contact
from apps.leadgen.sources.base import RawContactRecord
from apps.outreach.discovery.roles import (
    CATEGORY_DECISION_MAKER,
    CATEGORY_FOUNDER,
    CATEGORY_RECRUITER,
    FAMILY_EXECUTIVE,
    FAMILY_HIRING_MANAGER,
    FAMILY_LEADERSHIP,
    RoleClassification,
)
from apps.outreach.discovery.scoring import ScoreResult


#: Mapping of a discovery category onto the leadgen persona taxonomy.
#: The leadgen persona describes the influence on *technical* hiring, so
#: a recruiter is a tier B persona and a founder a tier C persona.
PERSONA_BY_CATEGORY: dict[str, str] = {
    CATEGORY_RECRUITER: PERSONA_TIER_B,
    CATEGORY_FOUNDER: PERSONA_TIER_C,
    CATEGORY_DECISION_MAKER: PERSONA_TIER_C,
}

#: Role families that describe a *technical* hiring decision-maker.
_TECHNICAL_FAMILIES = {FAMILY_LEADERSHIP, FAMILY_HIRING_MANAGER, FAMILY_EXECUTIVE}


@dataclass
class PersistResult:
    """The outcome of persisting one batch."""

    created: int = 0
    updated: int = 0
    duplicates: int = 0
    review: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)
    contacts: list[Contact] = field(default_factory=list)


def persona_for(classification: RoleClassification) -> str:
    """The leadgen persona of a discovery classification."""
    if not classification.is_qualified:
        return PERSONA_UNCLASSIFIED
    persona = PERSONA_BY_CATEGORY.get(classification.category, PERSONA_TIER_C)
    if classification.family in _TECHNICAL_FAMILIES:
        return PERSONA_TIER_A
    return persona


def _source_record_id(candidate) -> str:
    """A stable source record id for a candidate."""
    if candidate.profile_url:
        return candidate.profile_url
    digest = hashlib.sha256(
        "|".join(
            [
                candidate.search_query or "",
                candidate.name or "",
                candidate.headline or "",
                candidate.location or "",
            ]
        ).encode("utf-8")
    ).hexdigest()[:32]
    return f"urn:candidate:{digest}"


def build_raw_record(candidate, *, source_name: str, permission_basis: str):
    """Convert a parsed candidate into a leadgen raw record."""
    return RawContactRecord(
        source_name=source_name,
        source_record_id=_source_record_id(candidate),
        full_name=candidate.name or "",
        current_job_title=candidate.headline or "",
        profile_url=candidate.profile_url or "",
        allow_missing_name=True,
        current_company_name=candidate.company or "",
        location=candidate.location or "",
        permission_basis=permission_basis,
        source_url=candidate.source_url or "",
        observed_at=candidate.discovered_at,
        raw={
            "search_query": candidate.search_query,
            "review_status": candidate.review_status,
            "notes": list(candidate.notes),
        },
    )


def upsert_candidate(
    candidate,
    *,
    classification: RoleClassification,
    score: ScoreResult,
    source_name: str,
    permission_basis: str = "public_web",
    query_text: str = "",
) -> tuple[Contact, bool]:
    """Store one candidate; returns ``(contact, created)``."""
    record = build_raw_record(
        candidate, source_name=source_name, permission_basis=permission_basis
    )
    contact, created = upsert_contact(record)
    contact.role_category = classification.category
    contact.role_score = score.score
    contact.role_evidence = {
        "classification": classification.to_dict(),
        "score": score.to_dict(),
        "search_query": query_text or candidate.search_query,
        "source": source_name,
        "source_url": candidate.source_url,
        "review_status": candidate.review_status,
    }
    contact.persona_category = persona_for(classification)
    contact.save(
        update_fields=[
            "role_category",
            "role_score",
            "role_evidence",
            "persona_category",
        ]
    )
    return contact, created


def register_query(
    *,
    source_name: str,
    query_text: str,
    role_category: str = "",
    country: str = "",
    industry: str = "",
    filters: dict | None = None,
) -> SearchQueryRecord:
    """Create (or fetch) the registry row of a planned query."""
    record, _ = SearchQueryRecord.objects.get_or_create(
        source_name=source_name,
        persona=role_category or "",
        country=country or "",
        industry=industry or "",
        query_text=query_text,
        defaults={
            "filters": filters or {},
            "role_category": role_category or "",
            "status": "planned",
        },
    )
    if role_category and record.role_category != role_category:
        record.role_category = role_category
        record.save(update_fields=["role_category"])
    return record


def record_ledger(
    *,
    query: SearchQueryRecord | None,
    source_name: str,
    status: str,
    started_at: datetime,
    duration_ms: int = 0,
    records_returned: int = 0,
    new_records: int = 0,
    duplicate_records: int = 0,
    review_records: int = 0,
    errors: list[str] | None = None,
    error_category: str = "",
    checkpoint: dict | None = None,
    metrics: dict | None = None,
    rate_limited: bool = False,
) -> DiscoveryLedgerEntry:
    """Write one execution to the ledger."""
    entry = DiscoveryLedgerEntry(
        query=query,
        source_name=source_name,
        status=status,
        records_returned=records_returned,
        new_records=new_records,
        duplicate_records=duplicate_records,
        review_records=review_records,
        errors=list(errors or []),
        rate_limited=rate_limited,
        checkpoint=checkpoint or {},
        metrics=metrics or {},
        duration_ms=duration_ms,
    )
    entry.save()
    return entry


def update_query(
    query: SearchQueryRecord,
    *,
    status: str | None = None,
    error_category: str | None = None,
    notes: str | None = None,
    checkpoint: dict | None = None,
    counters: dict | None = None,
    last_run_at: datetime | None = None,
) -> SearchQueryRecord:
    """Update the registry row of a query after an execution."""
    if status is not None:
        query.status = status
    if error_category is not None:
        query.error_category = error_category
    if notes is not None:
        query.notes = notes
    if checkpoint is not None:
        query.checkpoint = checkpoint
    if counters:
        query.records_returned += int(counters.get("returned", 0))
        query.new_records += int(counters.get("new", 0))
        query.duplicate_records += int(counters.get("duplicates", 0))
        query.ineligible_records += int(counters.get("ineligible", 0))
        query.review_records += int(counters.get("review", 0))
    if last_run_at is not None:
        query.last_run_at = last_run_at
    query.run_count += 1
    query.save()
    return query


def queue_review(contact: Contact, reason: str, detail: str = "") -> None:
    """Queue a contact for manual review (idempotent per reason)."""
    ReviewItem.objects.get_or_create(
        subject_type="contact",
        subject_id=str(contact.contact_id),
        reason=reason,
        defaults={"detail": detail},
    )


def known_profile_urls() -> set[str]:
    """Every profile URL that is already stored."""
    return {
        url
        for url in Contact.objects.exclude(linkedin_profile_url__isnull=True)
        .exclude(linkedin_profile_url="")
        .values_list("linkedin_profile_url", flat=True)
    }


def count_qualified(target_categories: tuple[str, ...] | None = None) -> int:
    """The number of stored, qualified profiles."""
    categories = target_categories or (CATEGORY_RECRUITER, CATEGORY_FOUNDER, CATEGORY_DECISION_MAKER)
    return (
        Contact.objects.filter(role_category__in=list(categories))
        .exclude(linkedin_profile_url__isnull=True)
        .exclude(linkedin_profile_url="")
        .exclude(name_obfuscated=True)
        .count()
    )


def metrics_snapshot() -> dict:
    """The counters of the stored profiles (for ``--status`` and reports)."""
    from apps.outreach.discovery.roles import (
        CATEGORY_EXCLUDED,
        CATEGORY_UNCLASSIFIED,
    )

    total = Contact.objects.count()
    with_url = Contact.objects.exclude(linkedin_profile_url__isnull=True).exclude(
        linkedin_profile_url=""
    ).count()
    named = Contact.objects.exclude(full_name="").count()
    by_category = {
        category: Contact.objects.filter(role_category=category).count()
        for category in (
            CATEGORY_RECRUITER,
            CATEGORY_FOUNDER,
            CATEGORY_DECISION_MAKER,
            CATEGORY_EXCLUDED,
            CATEGORY_UNCLASSIFIED,
            "",
        )
    }
    by_category.pop("", None)
    by_source = {
        source: Contact.objects.filter(source_name=source).count()
        for source in Contact.objects.exclude(source_name="")
        .values_list("source_name", flat=True)
        .distinct()
    }
    return {
        "total_contacts": total,
        "with_profile_url": with_url,
        "with_name": named,
        "qualified": count_qualified(),
        "by_category": by_category,
        "by_source": by_source,
        "queries": SearchQueryRecord.objects.count(),
        "queries_completed": SearchQueryRecord.objects.filter(status="completed").count(),
        "queries_blocked": SearchQueryRecord.objects.filter(status="blocked").count(),
        "queries_failed": SearchQueryRecord.objects.filter(status="failed").count(),
        "ledger_entries": DiscoveryLedgerEntry.objects.count(),
        "open_review_items": ReviewItem.objects.filter(status="open").count(),
        "provenance_rows": ContactSourceRecord.objects.count(),
    }
