"""Persistence and pipeline service for the lead-discovery subsystem.

The service owns the write path:

``import_records``
    validate -> resolve company -> classify persona -> upsert contact ->
    write provenance -> queue review items.

``validate_contacts``
    re-run the validation pipeline over stored records (after a manual
    correction, or to refresh stale observations).

``dedupe_contacts``
    group duplicates and mark the non-primary records.

``score_contacts``
    compute and store the lead score.

Every write keeps provenance.  Nothing is deleted: a rejected record
stays in the database with its rejection reason so the report can
distinguish "rejected" from "never seen".
"""

from __future__ import annotations

import csv
import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from django.db import transaction

from apps.leadgen.companies import (
    ELIGIBLE,
    SIZE_CONFIDENCE_APPROXIMATE,
    SIZE_CONFIDENCE_CONFLICT,
    SIZE_CONFIDENCE_EXACT,
    SIZE_CONFIDENCE_UNKNOWN,
    company_key,
    domain_of,
    merge_employee_counts,
    normalize_company_name,
    size_band_for,
    size_eligibility,
)
from apps.leadgen.config import LeadgenConfig
from apps.leadgen.dedup import find_duplicates, summarize
from apps.leadgen.models import (
    PERSONA_UNCLASSIFIED,
    VERIFICATION_REJECTED,
    VERIFICATION_REVIEW,
    Company,
    Contact,
    ContactSourceRecord,
    ReviewItem,
)
from apps.leadgen.personas import (
    classify_title,
    normalize_job_title,
    normalize_person_name,
    split_name,
)
from apps.leadgen.sources.base import RawCompanyRecord, RawContactRecord
from apps.leadgen.validation import (
    PROFILE_MISSING,
    assess_hiring_evidence,
    normalize_profile_url,
    validate_contact,
    validate_company,
    validate_employment,
)


logger = logging.getLogger(__name__)

DEFAULT_SUPPRESSION_PATH = Path("data/leadgen_suppressions.csv")


@dataclass
class ImportSummary:
    """Counters for one import run."""

    received: int = 0
    created: int = 0
    updated: int = 0
    duplicates: int = 0
    rejected: int = 0
    review: int = 0
    errors: list[str] = field(default_factory=list)
    contact_ids: list[str] = field(default_factory=list)

    @property
    def eligible(self) -> int:
        return self.created + self.updated - self.rejected - self.review


# ---------------------------------------------------------------------------
# Suppression list (opt-out / do-not-contact)
# ---------------------------------------------------------------------------


@dataclass
class Suppression:
    key: str
    reason: str = ""
    source: str = ""


def load_suppressions(path: str | Path | None = None) -> list[Suppression]:
    """Load the operator's suppression list.

    The file is optional; a missing file means "no suppressions", never
    an error.
    """
    target = Path(path or DEFAULT_SUPPRESSION_PATH)
    if not target.exists():
        return []
    result: list[Suppression] = []
    try:
        with target.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                key = (row.get("key") or row.get("profile_url") or row.get("name") or "").strip()
                if not key:
                    continue
                result.append(
                    Suppression(
                        key=key,
                        reason=(row.get("reason") or "").strip(),
                        source=(row.get("source") or "").strip(),
                    )
                )
    except OSError as exc:  # pragma: no cover - unreadable file
        logger.warning("could not read suppression list %s: %s", target, exc)
    return result


def suppression_keys(suppressions: list[Suppression]) -> set[str]:
    keys: set[str] = set()
    for suppression in suppressions:
        raw = suppression.key.strip()
        if not raw:
            continue
        keys.add(raw.lower())
        keys.add(normalize_person_name(raw))
        parsed = urlparse(raw if "://" in raw else f"https://{raw}")
        if parsed.netloc:
            keys.add(parsed.path.rstrip("/").lower())
    return keys


def is_suppressed(record: RawContactRecord, keys: set[str]) -> bool:
    """True when the record matches the operator's suppression list."""
    if not keys:
        return False
    candidates = {
        (record.profile_url or "").strip().lower(),
        normalize_person_name(record.full_name),
    }
    profile = (record.profile_url or "").strip().lower()
    if profile:
        parsed = urlparse(profile)
        if parsed.netloc:
            candidates.add(parsed.path.rstrip("/").lower())
    return any(candidate and candidate in keys for candidate in candidates)


def _is_a_person_name(name: str | None) -> bool:
    """Whether a string is a person's name.

    A link label ("Follow on LinkedIn", "Connect", "LinkedIn") describes
    the link on the page, not the person behind it.  Such a text is not
    a name: it is never stored as one, and an already stored one is
    cleared so the record falls back to "candidate, needs review".
    """
    from apps.leadgen.sources.web_toolkit import _looks_like_person_name

    raw = (name or "").strip()
    if not raw:
        return False
    return _looks_like_person_name(raw)


# ---------------------------------------------------------------------------
# Company resolution
# ---------------------------------------------------------------------------


def _lookup_company(name: str | None, website: str | None) -> Company | None:
    """Find an existing company by key, name or domain."""
    if not name and not website:
        return None
    if name:
        company = Company.objects.filter(key=company_key(name, website)).first()
        if company is not None:
            return company
        normalized = normalize_company_name(name)
        company = Company.objects.filter(normalized_name=normalized).first()
        if company is not None:
            return company
        for candidate in Company.objects.exclude(aliases=[]):
            aliases = {normalize_company_name(alias) for alias in (candidate.aliases or [])}
            if normalized in aliases:
                return candidate
    if website:
        domain = domain_of(website)
        if domain:
            return Company.objects.filter(domain=domain).first()
    return None


def resolve_company(
    record: RawContactRecord,
    *,
    source_name: str,
) -> Company:
    """Find or create the company of a record.

    Identity is the domain when known, otherwise the normalized name.
    A record whose name matches a known alias of an existing company is
    attached to that company (brand resolution) instead of creating a
    second employer.
    """
    website = (record.company_website or "").strip()
    name = (record.current_company_name or "").strip()
    key = company_key(name, website)
    normalized = normalize_company_name(name)
    from apps.leadgen.geo import region_for_country

    company = Company.objects.filter(key=key).first()
    if company is None and normalized:
        # Same name (a brand keeps the name of its company).
        company = Company.objects.filter(normalized_name=normalized).first()
    if company is None and normalized:
        # A name that a known company lists as an alias.
        for candidate in Company.objects.exclude(aliases=[]):
            aliases = {normalize_company_name(alias) for alias in (candidate.aliases or [])}
            if normalized in aliases:
                company = candidate
                break
    if company is None and website:
        domain = domain_of(website)
        if domain:
            company = Company.objects.filter(domain=domain).first()
    if company is None:
        company = Company(
            key=key,
            name=name or domain_of(website) or "Unknown company",
            normalized_name=normalized,
            website=website or None,
            domain=domain_of(website),
            linkedin_url=(record.company_linkedin_url or "").strip() or None,
            industry=record.industry or None,
            country=record.company_country or None,
            region=record.company_region
            or (region_for_country(record.company_country) if record.company_country else None),
            source_name=source_name,
            source_record_id=record.source_record_id,
        )
    else:
        if website and not company.website:
            company.website = website
        if domain_of(website) and not company.domain:
            company.domain = domain_of(website)
        if record.company_linkedin_url and not company.linkedin_url:
            company.linkedin_url = record.company_linkedin_url
        if record.industry and not company.industry:
            company.industry = record.industry
        if record.company_country:
            company.country = record.company_country
        if record.company_region:
            company.region = record.company_region
        elif record.company_country:
            from apps.leadgen.geo import region_for_country

            company.region = region_for_country(record.company_country)
        if name and name not in (company.aliases or []):
            aliases = list(company.aliases or [])
            if normalize_company_name(name) != company.normalized_name:
                aliases.append(name)
            company.aliases = aliases

    exact, minimum, maximum, conflicting = merge_employee_counts(
        current_exact=company.employee_count_exact,
        current_min=company.employee_count_min,
        current_max=company.employee_count_max,
        incoming_exact=record.employee_count_exact,
        incoming_min=record.employee_count_min,
        incoming_max=record.employee_count_max,
    )
    company.employee_count_exact = exact
    company.employee_count_min = minimum
    company.employee_count_max = maximum
    if exact is not None:
        from apps.leadgen.companies import size_band_for

        company.size_band = size_band_for(exact)
        company.size_confidence = "conflicting" if conflicting else "exact"
    elif minimum is not None or maximum is not None:
        from apps.leadgen.companies import size_band_for

        company.size_band = size_band_for(minimum if minimum is not None else maximum)
        company.size_confidence = "conflicting" if conflicting else "approximate"
    else:
        company.size_confidence = "unknown"
    if record.employee_count_source:
        company.size_source = record.employee_count_source
    if record.observed_at:
        company.size_observed_at = record.observed_at

    # A stated parent organisation is linked explicitly; a subsidiary is
    # never silently merged into its parent (and never silently treated
    # as an independent employer without a link).
    if record.parent_company_name:
        parent = _lookup_company(record.parent_company_name, None)
        if parent is None:
            parent = Company.objects.create(
                key=company_key(record.parent_company_name, None),
                name=record.parent_company_name,
                normalized_name=normalize_company_name(record.parent_company_name),
                source_name=source_name,
                source_record_id=record.source_record_id,
            )
        if parent.company_id != company.company_id:
            company.parent = parent
            aliases = list(parent.aliases or [])
            if company.name not in aliases:
                aliases.append(company.name)
            parent.aliases = aliases
            parent.save(update_fields=["aliases", "updated_at"])
    if conflicting:
        company.notes = (company.notes or "") + (
            "\nconflicting employee-count evidence across sources"
        ).strip()
    company.save()
    return company


# ---------------------------------------------------------------------------
# Company upsert (company discovery stage)
# ---------------------------------------------------------------------------


def upsert_company_record(record: RawCompanyRecord) -> tuple[Company, bool]:
    """Find or create the company of a company-discovery record.

    The same identity rules as :func:`resolve_company` apply: the
    domain wins over the name, and the size evidence is merged instead
    of being overwritten.  Returns ``(company, created)``.
    """
    website = (record.website or "").strip()
    name = (record.name or "").strip()
    domain = (record.domain or "").strip() or (domain_of(website) or "")
    key = f"domain:{domain}" if domain else company_key(name, None)
    normalized = normalize_company_name(name)

    company = Company.objects.filter(key=key).first()
    if company is None and normalized:
        company = Company.objects.filter(normalized_name=normalized).first()
    if company is None and domain:
        company = Company.objects.filter(domain=domain).first()

    created = company is None
    if company is None:
        company = Company(
            key=key,
            name=name or domain or "Unknown company",
            normalized_name=normalized,
            website=website or None,
            domain=domain or None,
            linkedin_url=(record.linkedin_url or "").strip() or None,
            industry=record.industry or None,
            country=record.country or None,
            region=record.region or None,
            source_name=record.source_name,
            source_record_id=record.source_record_id,
        )
    else:
        if website and not company.website:
            company.website = website
        if domain and not company.domain:
            company.domain = domain
        if record.linkedin_url and not company.linkedin_url:
            company.linkedin_url = record.linkedin_url
        if record.industry and not company.industry:
            company.industry = record.industry
        if record.country:
            company.country = record.country
        if record.region:
            company.region = record.region

    exact, minimum, maximum, conflicting = merge_employee_counts(
        current_exact=company.employee_count_exact,
        current_min=company.employee_count_min,
        current_max=company.employee_count_max,
        incoming_exact=record.employee_count_exact,
        incoming_min=record.employee_count_min,
        incoming_max=record.employee_count_max,
    )
    company.employee_count_exact = exact
    company.employee_count_min = minimum
    company.employee_count_max = maximum
    if exact is not None:
        company.size_band = size_band_for(exact)
        company.size_confidence = SIZE_CONFIDENCE_CONFLICT if conflicting else SIZE_CONFIDENCE_EXACT
    elif minimum is not None or maximum is not None:
        company.size_band = size_band_for(minimum if minimum is not None else maximum)
        company.size_confidence = SIZE_CONFIDENCE_CONFLICT if conflicting else SIZE_CONFIDENCE_APPROXIMATE
    else:
        company.size_confidence = SIZE_CONFIDENCE_UNKNOWN
    if record.employee_count_source:
        company.size_source = record.employee_count_source
    if record.observed_at:
        company.size_observed_at = record.observed_at

    if record.parent_company_name:
        parent = _lookup_company(record.parent_company_name, None)
        if parent is None:
            parent = Company.objects.create(
                key=company_key(record.parent_company_name, None),
                name=record.parent_company_name,
                normalized_name=normalize_company_name(record.parent_company_name),
                source_name=record.source_name,
                source_record_id=record.source_record_id,
            )
        if parent.company_id != company.company_id:
            company.parent = parent
    if conflicting:
        company.notes = (
            (company.notes or "") + "\nconflicting employee-count evidence across sources"
        ).strip()
    company.save()
    return company, created


# ---------------------------------------------------------------------------
# Contact upsert
# ---------------------------------------------------------------------------


def _find_existing_contact(record: RawContactRecord, company: Company | None) -> Contact | None:
    """Find an existing contact using the dedup hierarchy.

    The hierarchy is, from the strongest signal to the weakest:

    1. the **provenance** of the very same source record;
    2. the **professional profile URL** (canonicalised, so the host
       variant and the case of the slug do not matter);
    3. the **public profile identifier** - the slug alone, which catches
       a URL that was published with a different host or spelling;
    4. the **employer + the name + the role** - and, when the role is
       unknown on both sides, the employer + the name alone.

    A record that matches an existing contact is *merged* into it: the
    existing row and its provenance are kept, and the new sighting is
    added as another provenance row.
    """
    provenance = ContactSourceRecord.objects.filter(
        source_name=record.source_name, source_record_id=record.source_record_id
    ).first()
    if provenance:
        return provenance.contact

    profile = normalize_profile_url(record.profile_url)
    if profile.url and profile.status != PROFILE_MISSING:
        existing = Contact.objects.filter(linkedin_profile_url=profile.url).first()
        if existing:
            return existing
        identifier = (profile.identifier or "").strip().lower()
        if identifier:
            existing = Contact.objects.filter(
                linkedin_public_identifier__iexact=identifier
            ).first()
            if existing:
                return existing
            existing = Contact.objects.filter(
                linkedin_profile_url__iendswith=f"/in/{identifier}"
            ).first()
            if existing:
                return existing

    if company is not None and record.full_name:
        name = normalize_person_name(record.full_name)
        title = normalize_job_title(record.current_job_title)
        for candidate in Contact.objects.filter(company=company, normalized_name=name):
            candidate_title = normalize_job_title(candidate.current_job_title)
            if candidate_title == title:
                return candidate
            if not title and not candidate_title:
                # Both sides are URL-only candidates of the same person
                # at the same employer.
                return candidate
    return None


def upsert_contact(
    record: RawContactRecord,
    *,
    config: LeadgenConfig | None = None,
    company: Company | None = None,
) -> tuple[Contact, bool]:
    """Create or update the contact of a record.  Returns ``(contact, created)``."""
    config = config or LeadgenConfig()
    if company is None:
        company = resolve_company(record, source_name=record.source_name)

    existing = _find_existing_contact(record, company)
    created = existing is None

    incoming_name = (record.full_name or "").strip()
    if not _is_a_person_name(incoming_name):
        # A link label is not a name; the record keeps its profile URL
        # and becomes a candidate that needs review.
        incoming_name = ""

    if existing is None:
        first, last = split_name(incoming_name)
        existing = Contact(
            full_name=incoming_name,
            first_name=first,
            last_name=last,
            normalized_name=normalize_person_name(incoming_name),
        )
    elif incoming_name and not record.name_obfuscated:
        # A fresh, unmasked name replaces a masked one.
        first, last = split_name(incoming_name)
        existing.full_name = incoming_name
        existing.first_name = first
        existing.last_name = last
        existing.normalized_name = normalize_person_name(incoming_name)
    elif not _is_a_person_name(existing.full_name):
        # The stored name is a link label, not a name: clear it so the
        # record is treated as a candidate that needs review.
        existing.full_name = ""
        existing.first_name = None
        existing.last_name = None
        existing.normalized_name = ""

    existing.name_obfuscated = bool(record.name_obfuscated)

    classification = classify_title(
        record.current_job_title, company_industry=record.industry
    )
    profile = normalize_profile_url(record.profile_url)

    existing.current_job_title = record.current_job_title or existing.current_job_title
    existing.normalized_job_title = normalize_job_title(record.current_job_title)
    existing.persona_category = classification.persona
    existing.seniority = classification.seniority or existing.seniority
    existing.company = company
    existing.current_company_name = company.name
    existing.company_website = company.website or existing.company_website
    existing.company_linkedin_url = company.linkedin_url or existing.company_linkedin_url
    existing.employee_count_exact = company.employee_count_exact
    existing.employee_count_min = company.employee_count_min
    existing.employee_count_max = company.employee_count_max
    existing.company_size_confidence = company.size_confidence
    existing.company_size_source = company.size_source or existing.company_size_source
    existing.company_size_observed_at = (
        company.size_observed_at or existing.company_size_observed_at
    )
    existing.industry = record.industry or company.industry or existing.industry

    location_country = (record.country or "").strip()
    if not location_country and record.location:
        from apps.leadgen.geo import split_location

        city, country, region = split_location(record.location)
        location_country = country or ""
        existing.contact_city = existing.contact_city or city or ""
        existing.contact_region = existing.contact_region or region or ""
    existing.contact_country = location_country or existing.contact_country
    existing.contact_city = record.city or existing.contact_city
    existing.contact_region = record.region or existing.contact_region
    if not existing.contact_region and existing.contact_country:
        from apps.leadgen.geo import region_for_country

        existing.contact_region = region_for_country(existing.contact_country)

    if profile.url:
        existing.linkedin_profile_url = profile.url
        existing.profile_url_status = profile.status
        existing.linkedin_public_identifier = profile.identifier
    elif not existing.linkedin_profile_url:
        existing.profile_url_status = PROFILE_MISSING

    existing.remote_hiring_relevance = _remote_relevance(record)

    evidence = assess_hiring_evidence(
        job_postings_url=record.active_job_postings_url,
        job_families=record.relevant_job_families,
        persona=classification.persona,
        title=record.current_job_title,
    )
    existing.technical_hiring_evidence = evidence.to_dict()
    existing.active_job_postings_url = (
        record.active_job_postings_url or existing.active_job_postings_url
    )
    if record.relevant_job_families:
        existing.relevant_job_families = list(record.relevant_job_families)
    if record.public_professional_contact_channel:
        existing.public_professional_contact_channel = (
            record.public_professional_contact_channel
        )

    # The primary source attribution is the source that *discovered* the
    # contact.  A later sighting by another source is kept in the
    # provenance rows, but it never rewrites the attribution.
    if created:
        existing.source_name = record.source_name
        existing.source_record_id = record.source_record_id
    elif not existing.source_name:
        existing.source_name = record.source_name
        existing.source_record_id = record.source_record_id
    existing.source_url = record.source_url or existing.source_url
    if record.observed_at:
        existing.last_verified_at = record.observed_at

    # Validation is part of the import: a record is never stored without a
    # verification verdict.
    employment = validate_employment(
        observed_at=record.observed_at,
        last_verified_at=record.observed_at,
        title_looks_historical=classification.is_historical,
    )
    # The employment currency is part of the evidence: a historical role
    # is never an active hiring decision-maker.
    existing.technical_hiring_evidence["employment_current"] = employment.is_current
    existing.technical_hiring_evidence["employment_reason"] = employment.reason
    company_validation = validate_company(
        employee_count_exact=company.employee_count_exact,
        employee_count_min=company.employee_count_min,
        employee_count_max=company.employee_count_max,
        industry=company.industry,
        min_employees=config.min_employees,
        max_employees=config.max_employees,
    )
    verdict = validate_contact(
        full_name=existing.full_name,
        current_job_title=existing.current_job_title,
        profile_url=existing.linkedin_profile_url,
        persona=classification.persona,
        employment=employment,
        hiring_evidence=evidence,
        company=company_validation,
    )
    existing.verification_status = verdict.verification_status
    existing.confidence_score = verdict.confidence_score
    existing.confidence_level = verdict.confidence_level

    existing.save()

    # Provenance: one row per (source, record id).
    provenance, _ = ContactSourceRecord.objects.update_or_create(
        source_name=record.source_name,
        source_record_id=record.source_record_id,
        defaults={
            "contact": existing,
            "source_url": record.source_url or "",
            "permission_basis": record.permission_basis,
            "observed_at": record.observed_at or datetime.now(timezone.utc),
            "payload_hash": record.payload_hash,
            "raw_payload": record.raw or {},
            "is_primary": True,
        },
    )
    return existing, created


def _remote_relevance(record: RawContactRecord) -> str:
    text = " ".join(filter(None, [record.location, record.city, record.country])).lower()
    if "remote" in text:
        return "remote"
    if record.country:
        return "location_based"
    return "unknown"


# ---------------------------------------------------------------------------
# Import pipeline
# ---------------------------------------------------------------------------


@dataclass
class ImportResult:
    summary: ImportSummary
    contacts: list[Contact] = field(default_factory=list)


def import_records(
    records: list[RawContactRecord],
    *,
    config: LeadgenConfig | None = None,
    suppressions: list[Suppression] | None = None,
    dry_run: bool = False,
) -> ImportResult:
    """Import raw records into the database.

    The pipeline per record: validate -> resolve company -> classify ->
    upsert -> provenance -> review queue.
    """
    config = config or LeadgenConfig()
    summary = ImportSummary()
    suppression_set = suppression_keys(suppressions or [])
    contacts: list[Contact] = []

    for record in records:
        summary.received += 1
        if not (record.full_name or "").strip() and not record.allow_missing_name:
            summary.errors.append(
                f"{record.source_name}:{record.source_record_id}: missing name - skipped"
            )
            continue
        if is_suppressed(record, suppression_set):
            summary.errors.append(
                f"{record.source_name}:{record.source_record_id}: suppressed by "
                "the do-not-contact list"
            )
            continue

        if dry_run:
            summary.created += 1
            continue

        try:
            with transaction.atomic():
                company = resolve_company(record, source_name=record.source_name)
                contact, created = upsert_contact(
                    record, config=config, company=company
                )
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("import failed for %s: %s", record.source_record_id, exc)
            summary.errors.append(
                f"{record.source_name}:{record.source_record_id}: {exc}"
            )
            continue

        summary.created += int(created)
        summary.updated += int(not created)
        contacts.append(contact)
        summary.contact_ids.append(str(contact.contact_id))

        status = contact.verification_status
        if status == VERIFICATION_REJECTED:
            summary.rejected += 1
        elif status == VERIFICATION_REVIEW:
            summary.review += 1
            _queue_review(contact, ["imported with incomplete evidence"])
        if (
            company is not None
            and company.employee_count_exact is None
            and company.employee_count_min is None
            and company.employee_count_max is None
        ):
            ReviewItem.objects.get_or_create(
                subject_type="company",
                subject_id=str(company.company_id),
                reason="company_size_unknown",
                defaults={
                    "detail": "employee count not verifiable from an authorized source"
                },
            )

    return ImportResult(summary=summary, contacts=contacts)


def revalidate_contacts(
    contacts: list[Contact],
    *,
    config: LeadgenConfig | None = None,
) -> dict[str, int]:
    """Re-run the validation pipeline over stored contacts."""
    config = config or LeadgenConfig()
    counts = {"validated": 0, "review": 0, "rejected": 0, "verified": 0, "partial": 0}

    for contact in contacts:
        classification = classify_title(
            contact.current_job_title, company_industry=contact.industry
        )
        contact.persona_category = classification.persona
        contact.seniority = classification.seniority or contact.seniority

        profile = normalize_profile_url(contact.linkedin_profile_url)
        contact.profile_url_status = profile.status
        if profile.identifier:
            contact.linkedin_public_identifier = profile.identifier

        employment = validate_employment(
            observed_at=contact.last_verified_at,
            last_verified_at=contact.last_verified_at,
            title_looks_historical=classification.is_historical,
        )
        evidence = assess_hiring_evidence(
            job_postings_url=contact.active_job_postings_url,
            job_families=contact.relevant_job_families,
            persona=contact.persona_category,
            title=contact.current_job_title,
        )
        contact.technical_hiring_evidence = evidence.to_dict()
        contact.technical_hiring_evidence["employment_current"] = employment.is_current
        contact.technical_hiring_evidence["employment_reason"] = employment.reason

        company_validation = _company_validation_for(contact, config)
        verdict = validate_contact(
            full_name=contact.full_name,
            current_job_title=contact.current_job_title,
            profile_url=contact.linkedin_profile_url,
            persona=contact.persona_category,
            employment=employment,
            hiring_evidence=evidence,
            company=company_validation,
        )
        contact.verification_status = verdict.verification_status
        contact.confidence_score = verdict.confidence_score
        contact.confidence_level = verdict.confidence_level
        contact.last_verified_at = contact.last_verified_at or datetime.now(timezone.utc)
        contact.save()

        counts["validated"] += 1
        if verdict.verification_status == VERIFICATION_REVIEW:
            counts["review"] += 1
            _queue_review(contact, verdict.reasons)
        elif verdict.verification_status == VERIFICATION_REJECTED:
            counts["rejected"] += 1
        elif verdict.verification_status == "verified":
            counts["verified"] += 1
        else:
            counts["partial"] += 1

    return counts


def _company_validation_for(contact: Contact, config: LeadgenConfig):
    from apps.leadgen.validation import validate_company

    return validate_company(
        employee_count_exact=contact.employee_count_exact,
        employee_count_min=contact.employee_count_min,
        employee_count_max=contact.employee_count_max,
        industry=contact.industry,
        min_employees=config.min_employees,
        max_employees=config.max_employees,
    )


def _queue_review(contact: Contact, reasons: list[str]) -> None:
    ReviewItem.objects.get_or_create(
        subject_type="contact",
        subject_id=str(contact.contact_id),
        reason="needs_review",
        defaults={"detail": "; ".join(reasons)[:2000]},
    )


def propagate_company_facts(company) -> int:
    """Copy the verified company facts onto the contacts of that company.

    The employee count decides the eligibility of the contact, so it is
    always copied.  The employer's country is copied as well when the
    contact does not have one: it is the country of the **employer**
    (a fact the public article states), not the country of the person.
    """
    if (
        company.employee_count_exact is None
        and company.employee_count_min is None
        and company.employee_count_max is None
    ):
        return 0
    updated = 0
    for contact in company.contacts.all():
        contact.employee_count_exact = company.employee_count_exact
        contact.employee_count_min = company.employee_count_min
        contact.employee_count_max = company.employee_count_max
        contact.company_size_confidence = company.size_confidence
        contact.company_size_source = company.size_source or contact.company_size_source
        contact.company_size_observed_at = (
            company.size_observed_at or contact.company_size_observed_at
        )
        fields = [
            "employee_count_exact",
            "employee_count_min",
            "employee_count_max",
            "company_size_confidence",
            "company_size_source",
            "company_size_observed_at",
        ]
        if company.country and not contact.contact_country:
            contact.contact_country = company.country
            fields.append("contact_country")
        if company.region and not contact.contact_region:
            contact.contact_region = company.region
            fields.append("contact_region")
        contact.save(update_fields=[*fields, "updated_at"])
        updated += 1
    return updated


def queue_company_reviews(companies: list[Company], *, config: LeadgenConfig | None = None) -> int:
    """Queue companies whose size cannot be verified."""
    config = config or LeadgenConfig()
    queued = 0
    for company in companies:
        eligibility = size_eligibility(
            exact=company.employee_count_exact,
            minimum=company.employee_count_min,
            maximum=company.employee_count_max,
            min_employees=config.min_employees,
            max_employees=config.max_employees,
        )
        if eligibility == "unknown":
            ReviewItem.objects.get_or_create(
                subject_type="company",
                subject_id=str(company.company_id),
                reason="company_size_unknown",
                defaults={"detail": "employee count not verifiable from an authorized source"},
            )
            queued += 1
        elif eligibility == ELIGIBLE:
            company.verification_status = "verified"
            company.save(update_fields=["verification_status", "updated_at"])
        else:
            company.verification_status = VERIFICATION_REJECTED
            company.save(update_fields=["verification_status", "updated_at"])
    return queued


def deduplicate_contacts(contacts: list[Contact] | None = None) -> dict:
    """Group duplicate contacts and mark the non-primary records."""
    if contacts is None:
        contacts = list(Contact.objects.all())
    groups = find_duplicates(contacts)
    stats = summarize(contacts, groups)

    for group in groups:
        primary = next(
            (c for c in contacts if str(c.contact_id) == group.primary_id), None
        )
        for contact in contacts:
            if str(contact.contact_id) == group.primary_id:
                continue
            if str(contact.contact_id) not in group.member_ids:
                continue
            contact.duplicate_group_id = group.group_id
            contact.is_duplicate_group_primary = False
            contact.merged_into = primary
            note = (
                f"duplicate of {group.primary_id} "
                f"(method={group.method}, confidence={group.confidence})"
            )
            contact.notes = f"{contact.notes}\n{note}".strip() if contact.notes else note
            contact.save(
                update_fields=[
                    "duplicate_group_id",
                    "is_duplicate_group_primary",
                    "merged_into",
                    "notes",
                    "updated_at",
                ]
            )
        if primary is not None:
            primary.duplicate_group_id = group.group_id
            primary.is_duplicate_group_primary = True
            primary.save(
                update_fields=["duplicate_group_id", "is_duplicate_group_primary", "updated_at"]
            )

    return {
        "total": stats.total,
        "groups": stats.groups,
        "duplicates": stats.duplicates,
        "unique": stats.unique,
        "by_method": stats.by_method,
    }


def score_contacts(
    contacts: list[Contact] | None = None,
    *,
    config: LeadgenConfig | None = None,
) -> dict:
    """Compute and store the lead score for contacts."""
    from apps.leadgen.scoring import score_contact

    config = config or LeadgenConfig()
    if contacts is None:
        contacts = list(Contact.objects.all())
    eligible = 0
    for contact in contacts:
        result = score_contact(
            contact,
            weights=config.weights,
            min_employees=config.min_employees,
            max_employees=config.max_employees,
        )
        contact.lead_score = result.total
        contact.lead_score_breakdown = result.breakdown
        contact.save(update_fields=["lead_score", "lead_score_breakdown", "updated_at"])
        if result.eligible:
            eligible += 1
    return {"scored": len(contacts), "eligible": eligible}


def payload_digest(payload: dict) -> str:
    return hashlib.sha256(
        repr(sorted(payload.items())).encode("utf-8")
    ).hexdigest()


def unclassified_contacts() -> list[Contact]:
    return list(Contact.objects.filter(persona_category=PERSONA_UNCLASSIFIED))
