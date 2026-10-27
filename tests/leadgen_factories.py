"""Shared factories for the leadgen test-suite (not a test module)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from apps.leadgen.models import Company, Contact
from apps.leadgen.sources.base import RawContactRecord


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def make_record(
    *,
    source_name: str = "csv_import",
    source_record_id: str = "r1",
    full_name: str = "Ada Lovelace",
    title: str = "Engineering Manager",
    company: str = "Analytical Engines",
    website: str = "https://analytical-engines.example",
    profile_url: str = "https://www.linkedin.com/in/ada-lovelace",
    country: str = "United Kingdom",
    region: str = "Europe",
    city: str = "London",
    industry: str = "Software & SaaS",
    employee_count_exact: int | None = 200,
    employee_count_min: int | None = None,
    employee_count_max: int | None = None,
    job_postings_url: str = "",
    job_families: list[str] | None = None,
    location: str = "",
    permission_basis: str = "user_provided_export",
    observed_at: datetime | None = None,
    raw: dict | None = None,
) -> RawContactRecord:
    return RawContactRecord(
        source_name=source_name,
        source_record_id=source_record_id,
        full_name=full_name,
        current_job_title=title,
        profile_url=profile_url,
        current_company_name=company,
        company_website=website,
        location=location,
        country=country,
        region=region,
        city=city,
        industry=industry,
        employee_count_exact=employee_count_exact,
        employee_count_min=employee_count_min,
        employee_count_max=employee_count_max,
        active_job_postings_url=job_postings_url,
        relevant_job_families=list(job_families or []),
        permission_basis=permission_basis,
        observed_at=observed_at or utcnow(),
        raw=raw or {},
    )


def make_company(
    *,
    name: str = "Analytical Engines",
    domain: str | None = "analytical-engines.example",
    exact: int | None = 200,
    industry: str = "Software & SaaS",
    verification_status: str = "verified",
) -> Company:
    return Company.objects.create(
        key=f"domain:{domain or name}",
        name=name,
        normalized_name=name.lower(),
        domain=domain,
        website=f"https://{domain}" if domain else None,
        industry=industry,
        employee_count_exact=exact,
        size_band="50-200" if exact and exact <= 200 else None,
        size_confidence="exact" if exact else "unknown",
        verification_status=verification_status,
    )


def make_contact(
    *,
    full_name: str = "Ada Lovelace",
    title: str = "Engineering Manager",
    company: Company | None = None,
    persona: str = "tier_a_direct_technical_hiring",
    country: str = "United Kingdom",
    region: str = "Europe",
    city: str = "London",
    industry: str = "Software & SaaS",
    profile_url: str | None = None,
    exact: int | None = 200,
    verification_status: str = "verified",
    lead_score: float = 70.0,
    opt_out: bool = False,
    do_not_contact: bool = False,
    outreach_status: str = "not_reviewed",
    source_name: str = "csv_import",
    source_record_id: str = "r1",
    notes: str | None = None,
) -> Contact:
    first, _, last = full_name.partition(" ")
    return Contact.objects.create(
        full_name=full_name,
        first_name=first,
        last_name=last or None,
        normalized_name=full_name.lower(),
        current_job_title=title,
        normalized_job_title=(title or "").lower(),
        persona_category=persona,
        company=company,
        current_company_name=company.name if company else "Analytical Engines",
        company_website=company.website if company else None,
        employee_count_exact=exact,
        company_size_confidence="exact" if exact else "unknown",
        industry=industry,
        contact_country=country,
        contact_region=region,
        contact_city=city,
        linkedin_profile_url=profile_url,
        profile_url_status="verified" if profile_url else "missing",
        verification_status=verification_status,
        confidence_score=0.8,
        confidence_level="high",
        lead_score=lead_score,
        outreach_status=outreach_status,
        opt_out=opt_out,
        do_not_contact=do_not_contact,
        source_name=source_name,
        source_record_id=source_record_id,
        notes=notes,
        last_verified_at=utcnow(),
        technical_hiring_evidence={"method": "public_job_postings", "strength": 0.9},
    )


def stale_timestamp(days: int = 900) -> datetime:
    return utcnow() - timedelta(days=days)
