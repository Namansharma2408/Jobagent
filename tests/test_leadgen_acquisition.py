"""Acquisition pipeline: persistence, budgets, resume, eligibility.

The provider is stubbed (a deterministic adapter) or mocked at the HTTP
boundary.  A stub proves the *pipeline* behaves correctly; it is never
evidence that a live collection produced real contacts.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from django.db import transaction

from apps.leadgen.acquisition import (
    AcquisitionBudget,
    build_company_plan,
    build_people_plan,
    check_database_integrity,
    run_company_stage,
    run_enrichment_stage,
    run_people_stage,
)
from apps.leadgen.config import LeadgenConfig
from apps.leadgen.models import (
    Company,
    Contact,
    ContactSourceRecord,
    DiscoveryLedgerEntry,
    ReviewItem,
    SearchQueryRecord,
)
from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RawCompanyRecord,
    RawContactRecord,
    SourceCapabilities,
    SourceError,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class StubAdapter(ContactSourceAdapter):
    """A deterministic stand-in for a licensed API adapter."""

    name = "stub_api"
    type = "stub_api"
    dialect = "web"
    #: A metered source spends one credit per enriched record.
    credit_cost_per_record = 1
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=True,
        manual_import_required=False,
        supports_pagination=True,
        requires_credentials=False,
        supports_native_filters=True,
    )

    def __init__(self, **kwargs):
        super().__init__({"name": self.name, "enabled": True})
        self.per_page = kwargs.get("per_page", 2)
        self.people_pages = kwargs.get("people_pages", [])
        self.company_pages = kwargs.get("company_pages", [])
        self.enrichments = kwargs.get("enrichments", {})
        self.fail_on_page = kwargs.get("fail_on_page")
        self.calls: list[tuple] = []

    def fetch_people_page(self, query, *, page: int = 1) -> FetchResult:
        self.calls.append(("people", page))
        if self.fail_on_page is not None and page == self.fail_on_page:
            raise SourceError("provider exploded")
        entries = self.people_pages[page - 1] if page <= len(self.people_pages) else []
        records = [
            RawContactRecord(
                source_name=self.name,
                source_record_id=entry["id"],
                full_name=entry["name"],
                name_obfuscated=entry.get("obfuscated", False),
                current_job_title=entry.get("title", "Engineering Manager"),
                profile_url=entry.get("profile_url", ""),
                current_company_name=entry.get("company", "Analytical Engines"),
                company_website=entry.get("website", "https://analytical-engines.example"),
                country=entry.get("country", "Germany"),
                region=entry.get("region", "Europe"),
                employee_count_exact=entry.get("employees", 200),
                employee_count_source=self.name,
                permission_basis="licensed_provider",
                observed_at=utcnow(),
                raw=entry,
            )
            for entry in entries
        ]
        return FetchResult(
            records=records,
            pages_fetched=1,
            checkpoint={"page": page + 1, "total_entries": len(records)},
        )

    def fetch_companies_page(self, query, *, page: int = 1) -> FetchResult:
        self.calls.append(("companies", page))
        entries = self.company_pages[page - 1] if page <= len(self.company_pages) else []
        companies = [
            RawCompanyRecord(
                source_name=self.name,
                source_record_id=entry["id"],
                name=entry["name"],
                website=entry.get("website", "https://analytical-engines.example"),
                domain=entry.get("domain", "analytical-engines.example"),
                linkedin_url=entry.get("linkedin_url", ""),
                industry=entry.get("industry", "Software & SaaS"),
                employee_count_exact=entry.get("employees", 200),
                employee_count_source=self.name,
                country=entry.get("country", "Germany"),
                permission_basis="licensed_provider",
                observed_at=utcnow(),
                raw=entry,
            )
            for entry in entries
        ]
        return FetchResult(
            company_records=companies,
            pages_fetched=1,
            checkpoint={"page": page + 1},
        )

    def enrich_person(self, person_id: str):
        self.calls.append(("enrich", person_id))
        entry = self.enrichments.get(person_id)
        if entry is None:
            return None
        return RawContactRecord(
            source_name=self.name,
            source_record_id=person_id,
            full_name=entry["name"],
            current_job_title=entry.get("title", "Engineering Manager"),
            profile_url=entry.get("profile_url", ""),
            current_company_name=entry.get("company", "Analytical Engines"),
            company_website="https://analytical-engines.example",
            country=entry.get("country", "Germany"),
            employee_count_exact=entry.get("employees", 200),
            employee_count_source=self.name,
            permission_basis="licensed_provider",
            observed_at=utcnow(),
            raw=entry,
        )


def people_entry(index: int, **kwargs) -> dict:
    entry = {
        "id": f"p-{index}",
        "name": f"Person {index}",
        "title": "Engineering Manager",
        "company": f"Company {index}",
        "website": f"https://company{index}.example",
        "country": "Germany",
        "employees": 200,
    }
    entry.update(kwargs)
    return entry


def make_entry(persona="tier_a_direct_technical_hiring", country="Germany", band="50-200"):
    from apps.leadgen.queries import QueryPlanEntry

    entry = QueryPlanEntry(
        persona=persona,
        title_group=("engineering manager",),
        country=country,
        region="Europe",
        size_band=band,
        dialect="web",
    )
    entry.filters = {
        "current_title": ["engineering manager"],
        "location": country,
        "company_size": band,
    }
    return entry


# -- persistence ------------------------------------------------------------


@pytest.mark.django_db
def test_the_company_stage_persists_companies_with_size_evidence():
    adapter = StubAdapter(
        company_pages=[
            [
                {
                    "id": "o-1",
                    "name": "Analytical Engines",
                    "employees": 120,
                    "domain": "analytical-engines.example",
                }
            ]
        ]
    )
    result = run_company_stage(
        adapter=adapter,
        entries=[make_entry()],
        config=LeadgenConfig(),
    )
    company = Company.objects.get()
    assert company.name == "Analytical Engines"
    assert company.employee_count_exact == 120
    assert company.size_confidence == "exact"
    assert company.size_source == "stub_api"
    assert company.size_observed_at is not None
    assert result.companies_created == 1
    assert DiscoveryLedgerEntry.objects.count() == 1


@pytest.mark.django_db
def test_the_people_stage_persists_contacts_with_provenance():
    adapter = StubAdapter(people_pages=[[people_entry(1), people_entry(2)]])
    result = run_people_stage(
        adapter=adapter,
        entries=[make_entry()],
        config=LeadgenConfig(),
    )
    assert result.contacts_created == 2
    assert Contact.objects.count() == 2
    assert ContactSourceRecord.objects.count() == 2
    contact = Contact.objects.get(source_record_id="p-1")
    assert contact.persona_category == "tier_a_direct_technical_hiring"
    assert contact.employee_count_exact == 200
    assert contact.source_name == "stub_api"
    assert contact.lead_score > 0
    provenance = ContactSourceRecord.objects.get(source_record_id="p-1")
    assert provenance.permission_basis == "licensed_provider"
    assert provenance.raw_payload["id"] == "p-1"


@pytest.mark.django_db
def test_a_search_job_and_a_ledger_entry_are_persisted():
    adapter = StubAdapter(people_pages=[[people_entry(1)]])
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())

    job = SearchQueryRecord.objects.get()
    assert job.source_name == "stub_api"
    assert job.persona == "tier_a_direct_technical_hiring"
    assert job.country == "Germany"
    assert job.size_band == "50-200"
    assert job.status == "completed"
    assert job.run_count == 1
    assert job.checkpoint["page"] == 2

    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.status == "completed"
    assert ledger.records_returned == 1
    assert ledger.new_records == 1
    assert ledger.pages_fetched == 1


# -- eligibility ------------------------------------------------------------


@pytest.mark.django_db
def test_the_eligible_queryset_agrees_with_the_property():
    eligible = make_contact_stub(persona="tier_a_direct_technical_hiring", employees=200)
    make_contact_stub(persona="tier_a_direct_technical_hiring", employees=9000)
    make_contact_stub(persona="unclassified", employees=200)
    make_contact_stub(persona="tier_a_direct_technical_hiring", employees=200, opt_out=True)
    make_contact_stub(persona="tier_a_direct_technical_hiring", employees=None)

    by_property = [c for c in Contact.objects.all() if c.is_eligible]
    by_queryset = list(Contact.objects.eligible())
    assert len(by_property) == len(by_queryset) == 1
    assert by_property[0].contact_id == eligible.contact_id


@pytest.mark.django_db
def test_an_unknown_company_size_is_never_eligible():
    make_contact_stub(persona="tier_a_direct_technical_hiring", employees=None)
    assert Contact.objects.eligible().count() == 0


@pytest.mark.django_db
def test_a_masked_name_is_not_eligible():
    adapter = StubAdapter(
        people_pages=[[people_entry(1, name="John Do***e", obfuscated=True)]]
    )
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())
    contact = Contact.objects.get()
    assert contact.name_obfuscated is True
    assert contact.is_eligible is False
    assert Contact.objects.eligible().count() == 0


@pytest.mark.django_db
def test_a_contact_without_a_profile_url_goes_to_review():
    adapter = StubAdapter(people_pages=[[people_entry(1, profile_url="")]])
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())
    contact = Contact.objects.get()
    assert contact.verification_status == "needs_review"
    assert ReviewItem.objects.filter(subject_type="contact").exists()


# -- budgets and the target -------------------------------------------------


@pytest.mark.django_db
def test_the_run_stops_when_the_target_is_reached():
    adapter = StubAdapter(
        per_page=2,
        people_pages=[
            [people_entry(1), people_entry(2)],
            [people_entry(3), people_entry(4)],
            [people_entry(5), people_entry(6)],
        ],
    )
    result = run_people_stage(
        adapter=adapter,
        entries=[make_entry()],
        config=LeadgenConfig(),
        target=2,
    )
    assert result.stopped_reason == "target_reached"
    assert result.eligible >= 2
    # The remaining pages were never fetched.
    assert ("people", 3) not in adapter.calls


@pytest.mark.django_db
def test_the_request_budget_stops_the_run_and_is_reported():
    adapter = StubAdapter(
        per_page=1,
        people_pages=[[people_entry(1)], [people_entry(2)], [people_entry(3)]],
    )
    result = run_people_stage(
        adapter=adapter,
        entries=[make_entry()],
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_requests=1),
    )
    assert result.stopped_reason == "budget_exhausted"
    assert result.requests_made <= 1


@pytest.mark.django_db
def test_the_record_budget_stops_the_run():
    adapter = StubAdapter(
        per_page=1,
        people_pages=[[people_entry(1)], [people_entry(2)], [people_entry(3)]],
    )
    result = run_people_stage(
        adapter=adapter,
        entries=[make_entry()],
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_records=1),
    )
    assert result.stopped_reason == "budget_exhausted"
    assert result.records_fetched <= 1


@pytest.mark.django_db
def test_a_failed_page_is_recorded_and_does_not_crash_the_run():
    adapter = StubAdapter(per_page=1, people_pages=[[people_entry(1)]], fail_on_page=2)
    result = run_people_stage(
        adapter=adapter,
        entries=[make_entry()],
        config=LeadgenConfig(),
    )
    assert result.jobs_failed == 1
    assert result.errors
    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.status == "failed"
    assert ledger.errors


# -- resumability and idempotency -------------------------------------------


@pytest.mark.django_db
def test_an_interrupted_run_resumes_from_the_checkpoint():
    adapter = StubAdapter(
        per_page=1,
        people_pages=[[people_entry(1)], [people_entry(2)]],
        fail_on_page=2,
    )
    first = run_people_stage(
        adapter=adapter, entries=[make_entry()], config=LeadgenConfig()
    )
    assert first.jobs_failed == 1
    job = SearchQueryRecord.objects.get()
    assert job.checkpoint["page"] == 2

    # The provider recovers; the resumed run continues at page 2.
    healthy = StubAdapter(per_page=1, people_pages=[[], [people_entry(2)]])
    second = run_people_stage(
        adapter=healthy, entries=[make_entry()], config=LeadgenConfig(), resume=True
    )
    assert second.jobs_skipped == 0
    assert healthy.calls[0] == ("people", 2)
    assert Contact.objects.count() == 2


@pytest.mark.django_db
def test_a_completed_job_is_skipped_on_resume():
    adapter = StubAdapter(per_page=2, people_pages=[[people_entry(1)]])
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())

    again = StubAdapter(per_page=2, people_pages=[[people_entry(1)]])
    result = run_people_stage(
        adapter=again, entries=[make_entry()], config=LeadgenConfig(), resume=True
    )
    assert result.jobs_skipped == 1
    assert again.calls == []
    assert Contact.objects.count() == 1


@pytest.mark.django_db
def test_a_repeated_run_is_idempotent():
    adapter = StubAdapter(per_page=2, people_pages=[[people_entry(1), people_entry(2)]])
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())
    first_count = Contact.objects.count()
    first_provenance = ContactSourceRecord.objects.count()

    second = StubAdapter(per_page=2, people_pages=[[people_entry(1), people_entry(2)]])
    result = run_people_stage(
        adapter=second, entries=[make_entry()], config=LeadgenConfig()
    )
    assert result.contacts_created == 0
    assert result.contacts_updated == 2
    assert Contact.objects.count() == first_count
    assert ContactSourceRecord.objects.count() == first_provenance


@pytest.mark.django_db
def test_the_same_person_from_two_sources_is_merged_not_duplicated():
    from apps.leadgen.service import import_records

    record = RawContactRecord(
        source_name="stub_api",
        source_record_id="p-1",
        full_name="Ada Lovelace",
        current_job_title="Engineering Manager",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
        current_company_name="Analytical Engines",
        company_website="https://analytical-engines.example",
        country="Germany",
        employee_count_exact=200,
        permission_basis="licensed_provider",
        observed_at=utcnow(),
    )
    import_records([record], config=LeadgenConfig())
    other = RawContactRecord(
        source_name="other_api",
        source_record_id="x-9",
        full_name="Ada Lovelace",
        current_job_title="Engineering Manager",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
        current_company_name="Analytical Engines",
        company_website="https://analytical-engines.example",
        country="Germany",
        employee_count_exact=200,
        permission_basis="licensed_provider",
        observed_at=utcnow(),
    )
    import_records([other], config=LeadgenConfig())
    assert Contact.objects.count() == 1
    # The provenance of both sightings is kept.
    assert ContactSourceRecord.objects.count() == 2


# -- suppression ------------------------------------------------------------


@pytest.mark.django_db
def test_a_suppressed_person_is_never_stored(tmp_path, monkeypatch):
    suppression = tmp_path / "suppressions.csv"
    suppression.write_text(
        "key,reason\nhttps://www.linkedin.com/in/person-1,opt-out\n", encoding="utf-8"
    )
    monkeypatch.setattr("apps.leadgen.service.DEFAULT_SUPPRESSION_PATH", suppression)

    adapter = StubAdapter(
        per_page=2,
        people_pages=[
            [
                people_entry(1, profile_url="https://www.linkedin.com/in/person-1"),
                people_entry(2),
            ]
        ],
    )
    result = run_people_stage(
        adapter=adapter, entries=[make_entry()], config=LeadgenConfig()
    )
    assert Contact.objects.count() == 1
    assert not Contact.objects.filter(source_record_id="p-1").exists()
    assert any("suppressed" in error for error in result.errors)


# -- enrichment -------------------------------------------------------------


@pytest.mark.django_db
def test_the_enrichment_stage_fills_the_missing_profile_url():
    adapter = StubAdapter(people_pages=[[people_entry(1, profile_url="")]])
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())
    assert Contact.objects.get().linkedin_profile_url is None

    enricher = StubAdapter(
        enrichments={
            "p-1": {
                "name": "Person 1",
                "profile_url": "https://www.linkedin.com/in/person-1",
                "country": "Germany",
            }
        }
    )
    result = run_enrichment_stage(
        adapter=enricher, config=LeadgenConfig(), budget=AcquisitionBudget(max_credits=10)
    )
    assert result.jobs_executed == 1
    contact = Contact.objects.get()
    assert contact.linkedin_profile_url == "https://www.linkedin.com/in/person-1"


@pytest.mark.django_db
def test_the_enrichment_stage_respects_the_credit_budget():
    adapter = StubAdapter(
        per_page=1,
        people_pages=[[people_entry(1, profile_url="")], [people_entry(2, profile_url="")]],
    )
    run_people_stage(adapter=adapter, entries=[make_entry()], config=LeadgenConfig())

    enricher = StubAdapter(
        enrichments={
            "p-1": {"name": "Person 1", "profile_url": "https://x/1"},
            "p-2": {"name": "Person 2", "profile_url": "https://x/2"},
        }
    )
    result = run_enrichment_stage(
        adapter=enricher, config=LeadgenConfig(), budget=AcquisitionBudget(max_credits=1)
    )
    assert result.stopped_reason == "budget_exhausted"
    assert result.jobs_executed == 1


# -- integrity and plans ----------------------------------------------------


@pytest.mark.django_db
def test_the_database_integrity_check_passes_after_a_batch():
    report = check_database_integrity()
    assert report["ok"] is True
    assert report["quick_check"] == "ok"


@pytest.mark.django_db
def test_the_people_plan_is_crossed_by_persona_country_and_band():
    plan = build_people_plan(
        personas=["tier_a_direct_technical_hiring"],
        countries=["Germany", "India"],
        region_of={"Germany": "Europe", "India": "Asia-Pacific"},
        size_bands=["50-200", "201-500"],
    )
    # 4 narrow title groups x 2 countries x 2 size bands
    assert len(plan) == 16
    assert {entry.country for entry in plan} == {"Germany", "India"}
    assert {entry.size_band for entry in plan} == {"50-200", "201-500"}
    assert all(entry.filters["current_title"] for entry in plan)


@pytest.mark.django_db
def test_the_company_plan_is_crossed_by_country_and_band():
    plan = build_company_plan(
        countries=["Germany"],
        region_of={"Germany": "Europe"},
        size_bands=["50-200", "201-500"],
    )
    assert len(plan) == 2
    assert all(entry.filters["company_size"] for entry in plan)


# -- helpers ----------------------------------------------------------------


def make_contact_stub(
    *,
    persona="tier_a_direct_technical_hiring",
    employees=200,
    opt_out=False,
    verification_status="verified",
):
    index = Company.objects.count()
    company = Company.objects.create(
        key=f"domain:test{index}.example",
        name=f"Test Co {index}",
        normalized_name=f"test co {index}",
        domain=f"test{index}.example",
        employee_count_exact=employees,
    )
    return Contact.objects.create(
        full_name="Test Person",
        normalized_name="test person",
        current_job_title="Engineering Manager",
        normalized_job_title="engineering manager",
        persona_category=persona,
        company=company,
        current_company_name=company.name,
        employee_count_exact=employees,
        company_size_confidence="exact" if employees else "unknown",
        contact_country="Germany",
        contact_region="Europe",
        verification_status=verification_status,
        opt_out=opt_out,
        source_name="stub_api",
        source_record_id=f"stub-{Contact.objects.count()}",
    )


@pytest.mark.django_db
def test_a_failed_transaction_leaves_the_database_untouched():
    before = Contact.objects.count()
    with pytest.raises(RuntimeError):
        with transaction.atomic():
            Contact.objects.create(
                full_name="Broken",
                normalized_name="broken",
                persona_category="tier_a_direct_technical_hiring",
            )
            raise RuntimeError("boom")
    assert Contact.objects.count() == before
    assert check_database_integrity()["ok"] is True


# -- company size enrichment ------------------------------------------------


class EnrichingAdapter(StubAdapter):
    """A stub that can enrich a company."""

    def __init__(self, organizations=None, **kwargs):
        super().__init__(**kwargs)
        self.organizations = organizations or {}

    def enrich_organization(self, domain=None, *, linkedin_url=None, name=None):
        self.calls.append(("enrich_company", domain or linkedin_url))
        for key, record in self.organizations.items():
            if key in (domain or "") or key in (linkedin_url or ""):
                return record
        return None


@pytest.mark.django_db
def test_the_company_enrichment_stage_fills_the_missing_size():
    from apps.leadgen.acquisition import run_company_enrichment_stage

    company = Company.objects.create(
        key="domain:unknown.example",
        name="Unknown Co",
        normalized_name="unknown co",
        domain="unknown.example",
        website="https://unknown.example",
        size_confidence="unknown",
    )
    contact = Contact.objects.create(
        full_name="Test Person",
        normalized_name="test person",
        current_job_title="Engineering Manager",
        persona_category="tier_a_direct_technical_hiring",
        company=company,
        current_company_name=company.name,
        verification_status="needs_review",
        source_name="stub_api",
        source_record_id="p-1",
    )
    assert contact.is_eligible is False

    adapter = EnrichingAdapter(
        organizations={
            "unknown.example": RawCompanyRecord(
                source_name="stub_api",
                source_record_id="o-1",
                name="Unknown Co",
                website="https://unknown.example",
                domain="unknown.example",
                employee_count_exact=180,
                employee_count_source="stub_api",
                permission_basis="licensed_provider",
                observed_at=utcnow(),
            )
        }
    )
    result = run_company_enrichment_stage(
        adapter=adapter,
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_credits=10),
    )
    assert result.jobs_executed == 1
    company.refresh_from_db()
    assert company.employee_count_exact == 180
    assert company.size_confidence == "exact"
    contact.refresh_from_db()
    assert contact.employee_count_exact == 180
    assert contact.is_eligible is True


@pytest.mark.django_db
def test_the_company_enrichment_stage_respects_the_credit_budget():
    from apps.leadgen.acquisition import run_company_enrichment_stage

    for index in range(3):
        Company.objects.create(
            key=f"domain:co{index}.example",
            name=f"Co {index}",
            normalized_name=f"co {index}",
            domain=f"co{index}.example",
            website=f"https://co{index}.example",
            size_confidence="unknown",
        )
    adapter = EnrichingAdapter()
    result = run_company_enrichment_stage(
        adapter=adapter,
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_credits=1),
    )
    assert result.stopped_reason == "budget_exhausted"
    assert result.jobs_executed <= 1
