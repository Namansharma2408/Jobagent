"""People intelligence tests (offline; synthetic candidates + Waas fixtures)."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.company_intel.models import CompanyEmployment, CompanySource
from apps.company_intel.people import (
    associate_founders,
    candidates_from_people_store,
    promote_candidates,
)
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter
from apps.leadgen.models import Contact, Company

FIXTURES = Path(__file__).parent / "fixtures" / "company_intel"


def fixture_fetch(name: str):
    payload = (FIXTURES / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch


@pytest.fixture
def finku(db):
    source = CompanySource.objects.create(
        provider="workatastartup",
        name="waas-directory",
        base_url="https://www.workatastartup.com/companies",
    )
    # Hydrate from the company detail fixture: it carries founders.
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    from apps.company_intel.discovery import record_sighting, resolve_company

    company, _ = resolve_company(sighting, write=True)
    record_sighting(sighting, source=source, company=company)
    return company


@pytest.mark.django_db
def test_associate_founders_creates_contact_and_employment(finku):
    stats = associate_founders(finku)
    assert stats.contacts_created == 1
    assert stats.employments_created == 1
    contact = Contact.objects.get(full_name="Reinaldo Tendean")
    assert contact.persona_category == "tier_c_leadership"
    assert contact.role_category == "founder"
    assert contact.linkedin_profile_url == "https://www.linkedin.com/in/reinaldo-tendean/"
    employment = CompanyEmployment.objects.get(contact=contact, company=finku)
    assert employment.is_current is True
    assert employment.source == "waas"
    assert employment.role_category == "founder"
    # Idempotent: re-run updates, does not duplicate.
    stats2 = associate_founders(finku)
    assert stats2.contacts_created == 0
    assert CompanyEmployment.objects.filter(contact=contact, company=finku).count() == 1


@pytest.mark.django_db
def test_associate_founders_dry_run_writes_nothing(finku):
    stats = associate_founders(finku, dry_run=True)
    assert stats.contacts_created == 1
    assert Contact.objects.count() == 0
    assert CompanyEmployment.objects.count() == 0


@pytest.mark.django_db
def test_promote_candidates_maps_categories_and_personas(finku):
    candidates = [
        {
            "profile_url": "https://www.linkedin.com/in/engineer-one/",
            "name": "Eng One",
            "title": "Senior Software Engineer",
            "category": "ENGINEERING",
            "score": 80,
            "confidence": 0.9,
            "reason": "matched engineering titles",
        },
        {
            "profile_url": "https://www.linkedin.com/in/recruiter-one/",
            "name": "Rec One",
            "title": "Technical Recruiter",
            "category": "RECRUITING",
            "score": 70,
            "confidence": 0.7,
            "reason": "recruiting",
        },
        {
            "profile_url": "https://www.linkedin.com/in/excluded-one/",
            "name": "Excluded One",
            "title": "Accountant",
            "category": "EXCLUDED",
            "score": 5,
            "confidence": 0.2,
            "reason": "non-target",
        },
    ]
    stats = promote_candidates(finku, candidates)
    assert stats.contacts_created == 2
    assert stats.skipped == 1
    engineer = Contact.objects.get(full_name="Eng One")
    assert engineer.persona_category == "tier_a_direct_technical_hiring"
    assert engineer.role_category == "engineer"
    assert engineer.source_name == "linkedin_people_workflow"
    employment = CompanyEmployment.objects.get(contact=engineer, company=finku)
    assert employment.is_current is True
    assert employment.source == "linkedin"


@pytest.mark.django_db
def test_promote_candidates_closes_previous_employment_elsewhere(finku):
    other = Company.objects.create(
        key="domain:other.example",
        name="OtherCorp",
        normalized_name="othercorp",
        domain="other.example",
    )
    engineer_url = "https://www.linkedin.com/in/engineer-one/"
    promote_candidates(
        other,
        [
            {
                "profile_url": engineer_url,
                "name": "Eng One",
                "title": "Engineer",
                "category": "ENGINEERING",
                "score": 60,
                "confidence": 0.6,
                "reason": "",
            }
        ],
    )
    promote_candidates(
        finku,
        [
            {
                "profile_url": engineer_url,
                "name": "Eng One",
                "title": "Senior Engineer",
                "category": "ENGINEERING",
                "score": 80,
                "confidence": 0.9,
                "reason": "",
            }
        ],
    )
    former = CompanyEmployment.objects.get(
        company=other, contact__linkedin_public_identifier="engineer-one"
    )
    assert former.is_current is False
    assert former.employment_end is not None
    current = CompanyEmployment.objects.get(
        company=finku, contact__linkedin_public_identifier="engineer-one"
    )
    assert current.is_current is True


def test_candidates_from_people_store_filters_by_company(tmp_path):
    from apps.outreach.people_store import PeopleCandidateStore

    store = PeopleCandidateStore(db_path=tmp_path / "people.db")
    for record, comp in (
        ({"profile_url": "https://www.linkedin.com/in/a/", "name": "A Person",
          "title": "Engineer", "company_name": "Finku"}, "Finku"),
        ({"profile_url": "https://www.linkedin.com/in/b/", "name": "B Person",
          "title": "Engineer", "company_name": "UnrelatedCorp"}, "UnrelatedCorp"),
    ):
        store.upsert_discovery(
            [record],
            company=comp,
            company_url=f"https://www.linkedin.com/company/{comp.casefold()}",
        )
    for url in ("https://www.linkedin.com/in/a/", "https://www.linkedin.com/in/b/"):
        store.upsert_classification(
            url,
            category="ENGINEERING",
            score=80,
            reason="test",
            confidence=0.8,
        )
    rows = candidates_from_people_store(store, "Finku")
    assert [row["name"] for row in rows] == ["A Person"]
