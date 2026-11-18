"""Canonical opportunity ingest tests (Waas → DiscoveredJob + opportunity)."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.company_intel.discovery import sync_from_adapter
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanySource,
    JobSourceReference,
)
from apps.company_intel.opportunities import (
    ingest_waas_jobs,
    normalize_location,
    normalize_title,
    opportunity_fingerprint,
)
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter
from apps.discovery.models import DiscoveredJob
from apps.leadgen.models import Company

FIXTURES = Path(__file__).parent / "fixtures" / "company_intel"


def fixture_fetch(name: str):
    payload = (FIXTURES / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch


@pytest.fixture
def waas_setup(db):
    source = CompanySource.objects.create(
        provider="workatastartup",
        name="waas-directory",
        base_url="https://www.workatastartup.com/companies",
    )
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    sync_from_adapter(adapter, source=source)
    return source


def _finku_jobs():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    return list(sighting.jobs)


@pytest.mark.django_db
def test_ingest_creates_discovered_jobs_and_opportunities(waas_setup):
    source = waas_setup
    finku = Company.objects.get(name="Finku")
    stats = ingest_waas_jobs(_finku_jobs(), company=finku, source=source)
    assert stats.jobs_seen == 2
    assert stats.jobs_created == 2
    assert stats.opportunities_created == 2
    assert stats.references_written == 2
    assert DiscoveredJob.objects.filter(provider="workatastartup").count() == 2
    assert CompanyJobOpportunity.objects.filter(company=finku).count() == 2
    assert JobSourceReference.objects.count() == 2
    ref = JobSourceReference.objects.get(external_job_id="48913")
    assert ref.discovered_job is not None
    assert ref.discovered_job.external_job_id == "48913"
    assert ref.discovered_job.provider == "workatastartup"


@pytest.mark.django_db
def test_ingest_is_idempotent(waas_setup):
    source = waas_setup
    finku = Company.objects.get(name="Finku")
    first = ingest_waas_jobs(_finku_jobs(), company=finku, source=source)
    second = ingest_waas_jobs(_finku_jobs(), company=finku, source=source)
    assert first.jobs_created == 2
    assert second.jobs_created == 0
    assert second.jobs_updated == 2
    assert second.opportunities_created == 0
    assert DiscoveredJob.objects.count() == 2
    assert CompanyJobOpportunity.objects.count() == 2
    assert JobSourceReference.objects.count() == 2


@pytest.mark.django_db
def test_pipeline_sync_with_ingest_jobs_flag(db):
    source = CompanySource.objects.create(
        provider="workatastartup",
        name="waas-directory",
        base_url="https://www.workatastartup.com/companies",
    )
    stats = sync_from_adapter(
        WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html")),
        source=source,
        ingest_jobs=True,
    )
    assert stats.jobs_seen == 14
    assert stats.jobs_ingested == 14
    # Codingal listed "Business Development Associate (Renewals)" twice
    # (98620, 117000) — one canonical opportunity, two source references.
    assert stats.opportunities_created == 13
    assert DiscoveredJob.objects.filter(provider="workatastartup").count() == 14
    from apps.company_intel.models import CompanyJobOpportunity, JobSourceReference

    ml = CompanyJobOpportunity.objects.get(normalized_title="business development associate renewals")
    assert ml.references.count() == 2
    assert JobSourceReference.objects.count() == 14
@pytest.mark.django_db
def test_detail_hydration_feeds_job_ingestion(waas_setup):
    from apps.company_intel.opportunities import ingest_waas_jobs as ingest

    finku = Company.objects.get(name="Finku")
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    stats = ingest(list(sighting.jobs), company=finku, source=waas_setup)
    assert stats.jobs_created == 2


def test_fingerprint_normalizes_case_and_whitespace():
    a = opportunity_fingerprint(7, "Sr Machine   Learning Engineer", "Jakarta, Indonesia")
    b = opportunity_fingerprint(7, "sr machine learning engineer", "jakarta indonesia")
    assert a == b
    c = opportunity_fingerprint(8, "sr machine learning engineer", "jakarta indonesia")
    assert a != c


def test_normalize_location_strips_punctuation():
    assert normalize_location("Jakarta, Jakarta, ID") == "jakarta jakarta id"
    assert normalize_title("Growth & Content Marketing!") == "growth content marketing"


@pytest.mark.django_db
def test_mark_stale_opportunities_expires_unseen_active(waas_setup):
    source = waas_setup
    finku = Company.objects.get(name="Finku")
    ingest_waas_jobs(_finku_jobs(), company=finku, source=source)
    from apps.company_intel.opportunities import mark_stale_opportunities

    keep_job = next(j for j in _finku_jobs() if j.source_job_id == "48913")
    kept = {
        opportunity_fingerprint(finku.pk, keep_job.title, keep_job.location)
    }
    flipped = mark_stale_opportunities(company=finku, seen_fingerprints=kept)
    assert flipped == 1
    assert CompanyJobOpportunity.objects.filter(
        company=finku, status="expired"
    ).count() == 1
    active = CompanyJobOpportunity.objects.get(
        company=finku, fingerprint__in=kept
    )
    assert active.status == "active"
    assert active.expired_at is None


@pytest.mark.django_db
def test_unavailable_jobs_are_skipped_not_created(waas_setup):
    source = waas_setup
    finku = Company.objects.get(name="Finku")
    jobs = _finku_jobs()
    hidden = [
        type(j)(**{**j.__dict__, "state": "filled"})
        for j in jobs[:1]
    ]
    stats = ingest_waas_jobs(hidden, company=finku, source=source)
    assert stats.jobs_seen == 1
    assert stats.jobs_created == 0
    assert DiscoveredJob.objects.count() == 0
    assert any("filled" in e for e in stats.errors)
