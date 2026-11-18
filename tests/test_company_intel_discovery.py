"""Persistence + orchestration tests for Waas company discovery.

Uses the real test database (pytest-django) and sanitized fixtures.
No network, no browser.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.company_intel.discovery import record_source_failure, sync_from_adapter
from apps.company_intel.models import CompanySource, CompanySourceRecord
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter
from apps.leadgen.models import Company

FIXTURES = Path(__file__).parent / "fixtures" / "company_intel"


def fixture_fetch(name: str):
    payload = (FIXTURES / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch


@pytest.fixture
def source(db):
    return CompanySource.objects.create(
        provider="workatastartup",
        name="waas-directory",
        title="Work at a Startup — directory",
        base_url="https://www.workatastartup.com/companies",
    )


@pytest.mark.django_db
def test_sync_from_directory_capture_creates_companies_and_records(source):
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    stats = sync_from_adapter(adapter, source=source)
    assert stats.companies_seen == 8
    assert stats.companies_created == 8
    assert stats.records_written == 8
    assert CompanySourceRecord.objects.count() == 8
    finku = Company.objects.get(name="Finku")
    assert finku.domain == "finku.id"
    record = CompanySourceRecord.objects.get(company=finku)
    assert record.yc_batch == "W22"
    assert record.yc_slug == "finku"
    assert record.visible_jobs == 2
    assert record.source_record_id == "finku"
    source.refresh_from_db()
    assert source.health_status == "healthy"
    assert source.checkpoint["pages_done"] == 1


@pytest.mark.django_db
def test_sync_is_idempotent(source):
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    first = sync_from_adapter(adapter, source=source)
    second = sync_from_adapter(adapter, source=source)
    assert first.companies_created == 8
    assert second.companies_created == 0
    assert second.companies_updated == 8
    assert CompanySourceRecord.objects.count() == 8
    assert Company.objects.count() == 8


@pytest.mark.django_db
def test_dry_run_writes_nothing(source):
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    stats = sync_from_adapter(adapter, source=source, dry_run=True)
    assert stats.companies_seen == 8
    assert Company.objects.count() == 0
    assert CompanySourceRecord.objects.count() == 0
    source.refresh_from_db()
    assert source.health_status == "healthy"  # untouched on dry-run


@pytest.mark.django_db
def test_detail_hydration_captures_founders_and_jobs(source):
    """Detail-page parse → persistence (directory payload replaced by detail)."""
    from apps.company_intel.discovery import record_sighting, resolve_company

    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    company, created = resolve_company(sighting, write=True)
    assert created
    record, _ = record_sighting(sighting, source=source, company=company)
    assert set(record.raw_payload["jobs"]) == {"103601", "48913"}
    founders = record.raw_payload["founders"]
    assert founders == [
        {
            "name": "Reinaldo Tendean",
            "linkedin_url": "https://www.linkedin.com/in/reinaldo-tendean/",
        }
    ]
    assert record.visible_jobs == 2
    assert record.yc_batch == "W22"
    # The reported team size was stored with provenance.
    assert company.employee_count_exact == 20
    assert company.size_source == "workatastartup"
    assert company.size_confidence == "reported"


@pytest.mark.django_db
def test_detail_fetch_failure_falls_back_to_directory_sighting(source):
    directory_html = (FIXTURES / "main-page.html").read_text(encoding="utf-8")

    def fetch(url: str) -> str:
        if url.rstrip("/").endswith("/companies"):
            return directory_html
        raise RuntimeError("detail page down")

    adapter = WorkAtAStartupAdapter(fetch=fetch)
    stats = sync_from_adapter(adapter, source=source, fetch_details=True)
    assert stats.companies_created == 8
    assert len(stats.errors) == 8
    assert CompanySourceRecord.objects.count() == 8


@pytest.mark.django_db
def test_existing_company_size_evidence_is_not_overwritten(source):
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    Company.objects.create(
        key="domain:finku.id",
        name="Finku",
        normalized_name="finku",
        website="finku.id",
        domain="finku.id",
        employee_count_exact=99,
        size_source="verified_count",
        size_confidence="exact",
    )
    sync_from_adapter(adapter, source=source)
    finku = Company.objects.get(domain="finku.id")
    assert finku.employee_count_exact == 99  # never overwritten


@pytest.mark.django_db
def test_record_failure_marks_source_and_recovers(source):
    record_source_failure(source, RuntimeError("boom"))
    record_source_failure(source, RuntimeError("boom"))
    record_source_failure(source, RuntimeError("boom"))
    source.refresh_from_db()
    assert source.health_status == "failing"
    assert source.consecutive_failures == 3
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    sync_from_adapter(adapter, source=source)
    source.refresh_from_db()
    assert source.health_status == "healthy"
    assert source.consecutive_failures == 0


@pytest.mark.django_db
def test_directory_sync_stores_job_sightings_as_counts(source):
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    stats = sync_from_adapter(adapter, source=source)
    assert stats.jobs_seen == 14
    assert CompanySourceRecord.objects.filter(is_hiring=True).count() == 8
