"""Company-aware people intelligence.

Two entry points, both offline-safe:

* :func:`associate_founders` — Waas-embedded founder LinkedIn URLs →
  leadgen.Contact + CompanyEmployment (source ``waas``).
* :func:`promote_candidates` — ranked candidates already produced by the
  existing LinkedIn people workflow (``apps.outreach``) → leadgen.Contact +
  CompanyEmployment (source ``linkedin``).

This module never browses LinkedIn itself. Live people discovery stays in
``main.py --people-outreach`` / :class:`CompanyPeopleWorkflow`.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from typing import Any, Iterable

from django.db import transaction
from django.utils import timezone

from apps.company_intel.async_boundary import run_orm_safely
from apps.company_intel.models import CompanyEmployment, CompanySourceRecord
from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
    PERSONA_UNCLASSIFIED,
    Contact,
)
from apps.leadgen.companies import normalize_company_name
from apps.leadgen.models import Company as LeadgenCompany
from apps.outreach.people_parser import canonical_profile_url

logger = logging.getLogger(__name__)

_ROLE_TO_PERSONA = {
    "FOUNDER": PERSONA_TIER_C,
    "ENGINEERING": PERSONA_TIER_A,
    "RECRUITING": PERSONA_TIER_B,
    "UNKNOWN": PERSONA_UNCLASSIFIED,
}
_ROLE_TO_CATEGORY = {
    "FOUNDER": "founder",
    "ENGINEERING": "engineer",
    "RECRUITING": "recruiter",
    "UNKNOWN": "unknown",
}


def _slug_of(linkedin_url: str) -> str | None:
    canonical = canonical_profile_url(linkedin_url or "")
    if canonical:
        tail = canonical.rstrip("/").rsplit("/", 1)[-1]
        return tail or None
    raw = (linkedin_url or "").rstrip("/")
    if "/in/" in raw:
        return raw.rsplit("/in/", 1)[-1].split("/", 1)[0] or None
    return None


def _confidence_level(score: float) -> str:
    if score >= 0.8:
        return "high"
    if score >= 0.5:
        return "medium"
    return "low"


@dataclass
class PeopleStats:
    contacts_created: int = 0
    contacts_updated: int = 0
    employments_created: int = 0
    employments_updated: int = 0
    employments_closed: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def _find_or_create_contact(
    *,
    full_name: str,
    linkedin_url: str | None,
    job_title: str | None,
    company_name: str,
    source_name: str,
    source_record_id: str,
    source_url: str | None,
    persona_category: str,
    role_category: str,
    confidence: float,
    dry_run: bool,
) -> tuple[Contact | None, bool]:
    slug = _slug_of(linkedin_url or "") if linkedin_url else None
    if slug:
        existing = Contact.objects.filter(linkedin_public_identifier=slug).first()
    else:
        existing = Contact.objects.filter(
            full_name__iexact=full_name.strip(),
            current_company_name__iexact=(company_name or "").strip(),
        ).first()
    if existing is not None:
        if dry_run:
            return existing, False
        changed = False
        if job_title and existing.current_job_title != job_title:
            existing.current_job_title = job_title
            changed = True
        if linkedin_url and not existing.linkedin_profile_url:
            existing.linkedin_profile_url = linkedin_url
            existing.linkedin_public_identifier = slug
            existing.profile_url_status = "known"
            changed = True
        if changed:
            existing.save()
        return existing, False

    normalized_name = " ".join((full_name or "").split()).casefold()
    contact = Contact(
        full_name=full_name.strip(),
        normalized_name=normalized_name,
        linkedin_profile_url=linkedin_url,
        linkedin_public_identifier=slug,
        profile_url_status="known" if linkedin_url else "missing",
        current_job_title=job_title,
        normalized_job_title=normalize_company_name(job_title) if job_title else None,
        persona_category=persona_category,
        role_category=role_category,
        role_score=float(confidence),
        role_evidence={"source": source_name, "via": "company_intel"},
        current_company_name=company_name,
        source_name=source_name,
        source_record_id=source_record_id,
        source_url=source_url,
        verification_status="unverified",
        confidence_score=float(confidence),
        confidence_level=_confidence_level(confidence),
        lead_score_breakdown={},
    )
    if dry_run:
        return None, True
    contact.save()
    return contact, True


def _record_employment(
    contact: Contact,
    company: LeadgenCompany,
    *,
    role_category: str,
    job_title: str | None,
    source: str,
    source_detail: str | None,
    confidence: float,
    dry_run: bool,
    stats: PeopleStats,
) -> None:
    employment, created = CompanyEmployment.objects.update_or_create(
        contact=contact,
        company=company,
        role_category=role_category,
        defaults={
            "job_title": job_title,
            "source": source,
            "source_detail": source_detail,
            "confidence": confidence,
            "is_current": True,
            "employment_end": None,
        },
    )
    if created:
        stats.employments_created += 1
    else:
        stats.employments_updated += 1
    # Close associations to other companies only on confirmed new roles.
    stale = CompanyEmployment.objects.filter(
        contact=contact, is_current=True
    ).exclude(company=company)
    for row in stale:
        row.is_current = False
        row.employment_end = timezone.now()
        row.save(update_fields=["is_current", "employment_end", "updated_at"])
        stats.employments_closed += 1


def associate_founders(
    company: LeadgenCompany, *, dry_run: bool = False
) -> PeopleStats:
    """Create/find contacts + employments for Waas-listed founders.

    Marker-aware: a loop-marked calling thread is re-dispatched to a
    dedicated worker thread.
    """
    return run_orm_safely(lambda: _associate_founders(company, dry_run=dry_run))


@transaction.atomic
def _associate_founders(
    company: LeadgenCompany, *, dry_run: bool = False
) -> PeopleStats:
    stats = PeopleStats()
    records = CompanySourceRecord.objects.filter(
        company=company, source__provider="workatastartup"
    )
    for record in records:
        founders = (record.raw_payload or {}).get("founders") or []
        for founder in founders:
            name = (founder or {}).get("name")
            if not name:
                stats.skipped += 1
                continue
            linkedin = (founder or {}).get("linkedin_url") or None
            contact, created = _find_or_create_contact(
                full_name=name,
                linkedin_url=linkedin,
                job_title="Founder",
                company_name=company.name,
                source_name="waas",
                source_record_id=record.source_record_id,
                source_url=record.profile_url,
                persona_category=PERSONA_TIER_C,
                role_category="founder",
                confidence=0.95,
                dry_run=dry_run,
            )
            if dry_run:
                stats.contacts_created += 1 if created else 0
                stats.contacts_updated += 0 if created else 1
                continue
            if created:
                stats.contacts_created += 1
            else:
                stats.contacts_updated += 1
            _record_employment(
                contact,
                company,
                role_category="founder",
                job_title="Founder",
                source="waas",
                source_detail=record.profile_url,
                confidence=0.95,
                dry_run=False,
                stats=stats,
            )
    if dry_run:
        transaction.set_rollback(True)
    return stats


def promote_candidates(
    company: LeadgenCompany,
    candidates: Iterable[dict[str, Any]],
    *,
    dry_run: bool = False,
) -> PeopleStats:
    """Promote existing people-workflow candidates into contacts/employments.

    ``candidates`` are dicts shaped like ``PeopleCandidateStore`` rows:
    ``profile_url``, ``name``, ``title``, ``category``, ``score``,
    ``confidence``, ``reason``. Marker-aware: a loop-marked calling thread
    is re-dispatched to a dedicated worker thread.
    """
    return run_orm_safely(
        lambda: _promote_candidates(company, candidates, dry_run=dry_run)
    )


@transaction.atomic
def _promote_candidates(
    company: LeadgenCompany,
    candidates: Iterable[dict[str, Any]],
    *,
    dry_run: bool,
) -> PeopleStats:
    stats = PeopleStats()
    for candidate in candidates:
        try:
            category = (candidate.get("category") or "UNKNOWN").upper()
            if category == "EXCLUDED":
                stats.skipped += 1
                continue
            name = (candidate.get("name") or "").strip()
            url = candidate.get("profile_url") or None
            if not name or not url:
                stats.skipped += 1
                continue
            persona = _ROLE_TO_PERSONA.get(category, PERSONA_UNCLASSIFIED)
            role_category = _ROLE_TO_CATEGORY.get(category, "unknown")
            confidence = float(candidate.get("confidence") or 0.0)
            contact, created = _find_or_create_contact(
                full_name=name,
                linkedin_url=url,
                job_title=(candidate.get("title") or None),
                company_name=company.name,
                source_name="linkedin_people_workflow",
                source_record_id=_slug_of(url) or hashlib.sha256(url.encode()).hexdigest()[:32],
                source_url=url,
                persona_category=persona,
                role_category=role_category,
                confidence=confidence,
                dry_run=dry_run,
            )
            if dry_run:
                stats.contacts_created += 1 if created else 0
                continue
            if created:
                stats.contacts_created += 1
            else:
                stats.contacts_updated += 1
            _record_employment(
                contact,
                company,
                role_category=role_category,
                job_title=(candidate.get("title") or None),
                source="linkedin",
                source_detail=candidate.get("source_page") or url,
                confidence=confidence,
                dry_run=False,
                stats=stats,
            )
        except Exception as exc:  # one candidate must never stop the batch
            logger.exception("[company_intel] failed to promote candidate")
            stats.errors.append(f"{candidate.get('profile_url')}:{exc}")
    if dry_run:
        transaction.set_rollback(True)
    return stats


def candidates_from_people_store(
    store,
    company_name: str,
    *,
    limit: int = 200,
) -> list[dict[str, Any]]:
    """Read classified/queued candidates for one company, without browsing.

    Uses only the public store API (``fetch_queue_batch``) and filters by
    company name — no LinkedIn access implied or performed.
    """
    states = ("queued", "classified", "ready_for_manual_outreach", "in_review")
    try:
        rows = store.fetch_queue_batch(states, limit=limit, offset=0)
    except Exception:
        logger.debug("[company_intel] people store read failed", exc_info=True)
        return []
    needle = company_name.casefold()
    return [row for row in rows if needle in (row.get("company") or "").casefold()]
