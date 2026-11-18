"""Qualification scoring tests (no network; controlled opportunities)."""

from __future__ import annotations

import pytest

from apps.company_intel import qualification as qual
from apps.company_intel.opportunities import (
    normalize_title,
    opportunity_fingerprint,
)
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanyQualification,
    CompanyScoreHistory,
    CompanySource,
    CompanySourceRecord,
)
from apps.company_intel.qualification import qualify_company
from apps.leadgen.models import Company


def make_company(name="Acme", key="domain:acme.example", **over):
    defaults = dict(
        key=key,
        name=name,
        normalized_name=name.casefold(),
        website="https://acme.example",
        domain="acme.example",
        employee_count_exact=40,
        size_source="workatastartup",
        size_confidence="reported",
    )
    defaults.update(over)
    return Company.objects.create(**defaults)


def make_source_record(company, is_hiring=True, batch="S24"):
    source = CompanySource.objects.create(
        provider="workatastartup", name=f"waas-{company.key}", base_url="https://www.workatastartup.com/companies"
    )
    return CompanySourceRecord.objects.create(
        source=source,
        company=company,
        source_record_id=company.normalized_name,
        profile_url=f"https://www.workatastartup.com/companies/{company.normalized_name}",
        yc_slug=company.normalized_name,
        yc_batch=batch,
        is_hiring=is_hiring,
        visible_jobs=3,
    )


def make_opportunity(company, title, *, remote=True, status="active", salary_min=None):
    return CompanyJobOpportunity.objects.create(
        company=company,
        fingerprint=opportunity_fingerprint(company.pk, title, "Remote" if remote else "Jakarta"),
        title=title,
        normalized_title=normalize_title(title),
        location="Remote" if remote else "Jakarta, Indonesia",
        remote=remote,
        status=status,
        salary_min=salary_min,
    )


@pytest.mark.django_db
def test_gate_no_hiring_signal_rejects(db):
    company = make_company()
    result = qualify_company(company)
    assert result.status == "rejected"
    assert "no_verified_hiring_signal" in result.rejection_reasons


@pytest.mark.django_db
def test_gate_location_ineligible_rejects(db, monkeypatch):
    company = make_company()
    make_source_record(company)
    make_opportunity(company, "Software Engineer", remote=False)
    monkeypatch.setattr(qual, "_eligible_countries", lambda: ["us"])
    # Location is Jakarta with no remote → gated.
    opportunity = CompanyJobOpportunity.objects.get(company=company)
    assert opportunity.remote is False
    result = qualify_company(company)
    assert result.status == "rejected"
    assert "location_ineligible" in result.rejection_reasons


@pytest.mark.django_db
def test_gate_no_relevant_roles_rejects(db):
    company = make_company()
    make_source_record(company)
    make_opportunity(company, "Account Executive", remote=True)
    result = qualify_company(company)
    assert result.status == "rejected"
    assert "no_relevant_roles" in result.rejection_reasons


@pytest.mark.django_db
def test_strong_company_scores_priority(db):
    company = make_company(name="Beta", key="domain:beta.example")
    make_source_record(company, batch="S25")
    make_opportunity(company, "Software Engineer", salary_min=100_000)
    make_opportunity(company, "Machine Learning Engineer", salary_min=120_000)
    make_opportunity(company, "Backend Engineer", salary_min=110_000)
    result = qualify_company(company)
    assert result.status in {"priority_a", "priority_b"}
    assert result.score > 55
    assert "no_verified_hiring_signal" not in result.rejection_reasons
    # History row appended with the same verdict.
    history = CompanyScoreHistory.objects.filter(company=company)
    assert history.count() == 1
    assert history.first().status == result.status


@pytest.mark.django_db
def test_badge_only_company_is_review_not_priority(db):
    company = make_company(name="Gamma", key="domain:gamma.example")
    make_source_record(company, batch="W22")
    result = qualify_company(company)
    # Badge present, no verified jobs: cannot be PRIORITY_A.
    assert result.status in {"review_required", "priority_b", "rejected"}
    assert result.score < 75


@pytest.mark.django_db
def test_requalify_updates_row_and_appends_history(db):
    company = make_company(name="Delta", key="domain:delta.example")
    make_source_record(company, batch="S25")
    make_opportunity(company, "Software Engineer", salary_min=100_000)
    make_opportunity(company, "Backend Engineer", salary_min=100_000)
    make_opportunity(company, "DevOps Engineer", salary_min=100_000)
    qualify_company(company, trigger="initial")
    qualify_company(company, trigger="recheck")
    assert CompanyQualification.objects.filter(company=company).count() == 1
    assert CompanyScoreHistory.objects.filter(company=company).count() == 2
    assert list(
        CompanyScoreHistory.objects.filter(company=company)
        .order_by("created_at")
        .values_list("trigger", flat=True)
    ) == ["initial", "recheck"]


@pytest.mark.django_db
def test_gates_run_before_weighted_score(db, monkeypatch):
    company = make_company(name="Epsilon", key="domain:epsilon.example")
    make_source_record(company, batch="S26")
    make_opportunity(company, "Marketing Manager", remote=True, salary_min=200_000)
    monkeypatch.setattr(
        qual, "_eligible_countries", lambda: []
    )
    # Marketing role only → no_relevant_roles gate rejects despite salary.
    result = qualify_company(company)
    assert result.status == "rejected"
    assert "no_relevant_roles" in result.rejection_reasons
    assert result.score == 0.0



def test_india_does_not_match_berlin():
    opportunity = type(
        "Opportunity",
        (),
        {"remote": False, "location": "Berlin, Germany"},
    )()

    assert not qual.location_eligible([opportunity], ["in"])


def test_us_does_not_match_austin_substring():
    opportunity = type(
        "Opportunity",
        (),
        {"remote": False, "location": "Austin, Texas"},
    )()

    assert not qual.location_eligible([opportunity], ["us"])


def test_india_matches_full_country_name():
    opportunity = type(
        "Opportunity",
        (),
        {"remote": False, "location": "Bengaluru, India"},
    )()

    assert qual.location_eligible([opportunity], ["in"])


def test_us_matches_country_token():
    opportunity = type(
        "Opportunity",
        (),
        {"remote": False, "location": "New York, US"},
    )()

    assert qual.location_eligible([opportunity], ["us"])


def test_role_keyword_matches_complete_word():
    assert qual._matches_role_keyword(
        "AI Engineer",
        ["ai"],
    )


def test_role_keyword_does_not_match_substring():
    assert not qual._matches_role_keyword(
        "Retail Operations Manager",
        ["ai"],
    )


def test_role_keyword_matches_phrase():
    assert qual._matches_role_keyword(
        "Senior Machine Learning Engineer",
        ["machine learning"],
    )