"""Validation: profile URLs, employment recency, hiring evidence, company."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


from apps.leadgen.models import PERSONA_TIER_A, PERSONA_UNCLASSIFIED
from apps.leadgen.validation import (
    PROFILE_INVALID,
    PROFILE_MISSING,
    PROFILE_UNVERIFIED,
    PROFILE_VERIFIED,
    assess_hiring_evidence,
    normalize_profile_url,
    validate_company,
    validate_contact,
    validate_employment,
)


def _now():
    return datetime.now(timezone.utc)


def test_linkedin_profile_url_is_canonicalised():
    result = normalize_profile_url("https://www.linkedin.com/in/Ada-Lovelace/?trk=x")
    assert result.status == PROFILE_VERIFIED
    assert result.url == "https://www.linkedin.com/in/ada-lovelace"
    assert result.identifier == "ada-lovelace"


def test_relative_profile_path_is_accepted():
    result = normalize_profile_url("/in/ada-lovelace")
    assert result.status == PROFILE_VERIFIED
    assert result.url == "https://www.linkedin.com/in/ada-lovelace"


def test_company_page_is_not_a_profile():
    result = normalize_profile_url("https://www.linkedin.com/company/acme")
    assert result.status == PROFILE_INVALID
    assert result.identifier is None


def test_job_page_is_not_a_profile():
    result = normalize_profile_url("https://www.linkedin.com/jobs/view/12345")
    assert result.status == PROFILE_INVALID


def test_missing_profile_url_is_explicit():
    result = normalize_profile_url("")
    assert result.status == PROFILE_MISSING
    result = normalize_profile_url(None)
    assert result.status == PROFILE_MISSING


def test_malformed_url_is_invalid():
    assert normalize_profile_url("not a url").status == PROFILE_INVALID
    assert normalize_profile_url("ftp://example.com/x").status == PROFILE_INVALID


def test_unknown_host_is_unverified_not_verified():
    result = normalize_profile_url("https://example.com/people/ada")
    assert result.status == PROFILE_UNVERIFIED


def test_public_identifier_is_not_invented():
    result = normalize_profile_url("https://www.linkedin.com/company/acme")
    assert result.identifier is None


def test_current_employment_is_current():
    result = validate_employment(observed_at=_now())
    assert result.is_current is True
    assert result.is_stale is False


def test_outdated_employment_is_stale():
    old = _now() - timedelta(days=900)
    result = validate_employment(observed_at=old)
    assert result.is_stale is True
    assert result.is_current is False
    assert result.confidence_penalty > 0


def test_employment_without_a_date_is_not_verified():
    result = validate_employment(observed_at=None)
    assert result.is_current is True
    assert "not verified" in result.reason


def test_historical_title_is_not_current():
    result = validate_employment(observed_at=_now(), title_looks_historical=True)
    assert result.is_current is False


def test_job_postings_are_hiring_evidence():
    evidence = assess_hiring_evidence(
        job_postings_url="https://acme.example/careers",
        job_families=["backend engineer"],
        persona=PERSONA_TIER_A,
        title="Engineering Manager",
    )
    assert evidence.method == "public_job_postings"
    assert evidence.claims_active_hiring is True
    assert evidence.strength > 0.5


def test_a_title_alone_is_not_hiring_evidence():
    evidence = assess_hiring_evidence(
        job_postings_url="",
        job_families=[],
        persona=PERSONA_TIER_A,
        title="Engineering Manager",
    )
    assert evidence.method == "role_implied_responsibility"
    assert evidence.claims_active_hiring is False


def test_no_evidence_at_all():
    evidence = assess_hiring_evidence(
        job_postings_url="",
        job_families=[],
        persona=PERSONA_UNCLASSIFIED,
        title="Analyst",
    )
    assert evidence.method == "none"
    assert evidence.strength == 0.0


def test_company_validation_flags_unknown_size():
    result = validate_company(
        employee_count_exact=None,
        employee_count_min=None,
        employee_count_max=None,
        industry="Software & SaaS",
    )
    assert result.size_eligibility == "unknown"
    assert result.needs_review is True


def test_company_validation_rejects_out_of_range():
    result = validate_company(
        employee_count_exact=5001,
        employee_count_min=None,
        employee_count_max=None,
        industry="Software & SaaS",
    )
    assert result.size_eligibility == "ineligible"


def test_contact_validation_verified_case():
    verdict = validate_contact(
        full_name="Ada Lovelace",
        current_job_title="Engineering Manager",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
        persona=PERSONA_TIER_A,
        employment=validate_employment(observed_at=_now()),
        hiring_evidence=assess_hiring_evidence(
            job_postings_url="https://acme.example/careers",
            job_families=["backend engineer"],
            persona=PERSONA_TIER_A,
        ),
        company=validate_company(
            employee_count_exact=200,
            employee_count_min=None,
            employee_count_max=None,
            industry="Software & SaaS",
        ),
    )
    assert verdict.verification_status == "verified"
    assert verdict.confidence_level == "high"
    assert verdict.needs_review is False


def test_contact_validation_needs_review_without_profile():
    verdict = validate_contact(
        full_name="Ada Lovelace",
        current_job_title="Engineering Manager",
        profile_url=None,
        persona=PERSONA_TIER_A,
        employment=validate_employment(observed_at=_now()),
        hiring_evidence=assess_hiring_evidence(
            job_postings_url="", job_families=[], persona=PERSONA_TIER_A
        ),
        company=validate_company(
            employee_count_exact=200,
            employee_count_min=None,
            employee_count_max=None,
            industry="Software & SaaS",
        ),
    )
    assert verdict.verification_status == "needs_review"
    assert verdict.needs_review is True


def test_contact_validation_rejects_ineligible_company():
    verdict = validate_contact(
        full_name="Ada Lovelace",
        current_job_title="Engineering Manager",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
        persona=PERSONA_TIER_A,
        employment=validate_employment(observed_at=_now()),
        hiring_evidence=assess_hiring_evidence(
            job_postings_url="", job_families=[], persona=PERSONA_TIER_A
        ),
        company=validate_company(
            employee_count_exact=5001,
            employee_count_min=None,
            employee_count_max=None,
            industry="Software & SaaS",
        ),
    )
    assert verdict.verification_status == "rejected"
    assert verdict.is_rejected is True


def test_unclassified_persona_is_reviewed():
    verdict = validate_contact(
        full_name="Ada Lovelace",
        current_job_title="Product Manager",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
        persona=PERSONA_UNCLASSIFIED,
        employment=validate_employment(observed_at=_now()),
        hiring_evidence=assess_hiring_evidence(
            job_postings_url="", job_families=[], persona=PERSONA_UNCLASSIFIED
        ),
        company=validate_company(
            employee_count_exact=200,
            employee_count_min=None,
            employee_count_max=None,
            industry="Software & SaaS",
        ),
    )
    assert verdict.verification_status == "needs_review"
