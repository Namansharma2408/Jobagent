"""Company size eligibility, band boundaries and industry fit."""

from __future__ import annotations

import pytest

from apps.leadgen.companies import (
    ELIGIBLE,
    INELIGIBLE,
    UNKNOWN,
    assess_size,
    classify_industry,
    company_key,
    domain_of,
    is_target_industry,
    merge_employee_counts,
    normalize_company_name,
    size_band_for,
    size_eligibility,
)


@pytest.mark.parametrize(
    "count,expected",
    [
        (49, INELIGIBLE),
        (50, ELIGIBLE),
        (200, ELIGIBLE),
        (201, ELIGIBLE),
        (500, ELIGIBLE),
        (501, ELIGIBLE),
        (1000, ELIGIBLE),
        (1001, ELIGIBLE),
        (5000, ELIGIBLE),
        (5001, INELIGIBLE),
    ],
)
def test_size_boundaries(count, expected):
    assert size_eligibility(exact=count) == expected


def test_unknown_size_is_not_eligible():
    assert size_eligibility(exact=None, minimum=None, maximum=None) == UNKNOWN


def test_reported_range_overlapping_the_target_is_eligible():
    assert size_eligibility(minimum=51, maximum=200) == ELIGIBLE
    assert size_eligibility(minimum=1001, maximum=5000) == ELIGIBLE


def test_reported_range_entirely_outside_is_ineligible():
    assert size_eligibility(minimum=10, maximum=40) == INELIGIBLE
    assert size_eligibility(minimum=5001, maximum=9000) == INELIGIBLE


def test_single_sided_range_uses_the_known_bound():
    assert size_eligibility(minimum=100, maximum=None) == ELIGIBLE
    assert size_eligibility(minimum=None, maximum=20) == INELIGIBLE


def test_bands_cover_the_target_range():
    assert size_band_for(50) == "50-200"
    assert size_band_for(200) == "50-200"
    assert size_band_for(201) == "201-500"
    assert size_band_for(500) == "201-500"
    assert size_band_for(501) == "501-1000"
    assert size_band_for(1000) == "501-1000"
    assert size_band_for(1001) == "1001-5000"
    assert size_band_for(5000) == "1001-5000"
    assert size_band_for(5001) is None


def test_assess_size_flags_conflicting_evidence():
    assessment = assess_size(
        exact=200, reported_exact=900, minimum=None, maximum=None
    )
    assert assessment.conflict is True
    assert assessment.confidence == "conflicting"
    assert assessment.eligibility == ELIGIBLE


def test_assess_size_marks_unknown():
    assessment = assess_size(exact=None, minimum=None, maximum=None)
    assert assessment.eligibility == UNKNOWN
    assert assessment.confidence == "unknown"
    assert assessment.band is None


def test_merge_employee_counts_prefers_exact():
    exact, low, high, conflict = merge_employee_counts(
        current_exact=None,
        current_min=51,
        current_max=200,
        incoming_exact=180,
    )
    assert exact == 180
    assert low is None and high is None
    assert conflict is False


def test_merge_employee_counts_reports_conflicts():
    exact, low, high, conflict = merge_employee_counts(
        current_exact=180,
        current_min=None,
        current_max=None,
        incoming_exact=900,
    )
    assert conflict is True
    # The stored observation is preserved and the contradiction is
    # reported, so the record goes to manual review instead of silently
    # trusting the newest number.
    assert exact == 180


def test_merge_employee_counts_keeps_ranges():
    exact, low, high, conflict = merge_employee_counts(
        current_exact=None,
        current_min=51,
        current_max=200,
        incoming_min=201,
        incoming_max=500,
    )
    assert (low, high) == (201, 500)
    assert conflict is True


def test_company_name_normalization_strips_legal_suffixes():
    assert normalize_company_name("Acme Software, Inc.") == "acme software"
    assert normalize_company_name("Acme Software GmbH") == "acme software"
    assert normalize_company_name("ACME SOFTWARE") == "acme software"


def test_domain_extraction():
    assert domain_of("https://www.Example.com/jobs") == "example.com"
    assert domain_of("example.com") == "example.com"
    assert domain_of("") is None


def test_company_key_prefers_the_domain():
    assert company_key("Acme", "https://acme.example") == "domain:acme.example"
    assert company_key("Acme", None) == "name:acme"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Cyber Security Inc", "Cybersecurity"),
        ("fintech payments", "Fintech & Payments"),
        ("cloud infrastructure", "Cloud & Developer Tools"),
        ("AI & machine learning platform", "AI & Data Infrastructure"),
        ("enterprise software", "Enterprise Software"),
        ("healthtech", "Health Technology"),
        ("IT consulting services", "IT Consulting & Product Engineering"),
        ("data analytics platform", "Data & Analytics Platforms"),
        ("e-commerce marketplace", "E-commerce Technology"),
        ("telecom software", "Telecommunications Software"),
    ],
)
def test_industry_classification(raw, expected):
    assert classify_industry(raw) == expected


def test_unknown_industry_is_not_target():
    assert classify_industry("Bakery") is None
    assert is_target_industry("Bakery") is False
    assert is_target_industry(None) is False


def test_generic_technology_is_a_target_industry():
    assert classify_industry("Some Software Company") == "Software & SaaS"
    assert is_target_industry("Other Technology") is True
