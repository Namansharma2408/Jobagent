"""Targeting orchestrator tests (offline; enrichment mocked)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import apps.company_intel.orchestration as orch
from apps.company_intel.discovery import record_sighting, resolve_company
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanyTargetingRun,
    OutreachCompanyAssociation,
    CompanySource,
)
from apps.company_intel.opportunities import ingest_waas_jobs
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter
from apps.discovery.models import DiscoveredJob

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
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    company, _ = resolve_company(sighting, write=True)
    record_sighting(sighting, source=source, company=company)
    ingest_waas_jobs(list(sighting.jobs), company=company, source=source)
    return company


def mock_enrichment_succeeded(monkeypatch):
    monkeypatch.setattr(
        orch,
        "enrich_company",
        lambda company: SimpleNamespace(
            status="succeeded",
            careers_url="https://finku.id/careers",
            ats_provider="greenhouse",
            ats_identifier="finku",
            ats_supported=True,
            error=None,
        ),
    )
    monkeypatch.setattr(orch, "candidates_from_people_store", lambda *a, **k: [])


@pytest.mark.django_db
def test_full_lifecycle_reaches_target_ready(finku, monkeypatch):
    mock_enrichment_succeeded(monkeypatch)
    run = orch.advance(finku)
    assert run.state == "target_ready"
    assert run.status == "succeeded"
    assert run.finished_at is not None
    events = list(run.events.order_by("created_at", "id").values_list("step", flat=True))
    for expected in ("enrich", "qualify", "people", "opportunities", "matching"):
        assert expected in events
    # Scores were computed through the existing matching engine.
    jobs = DiscoveredJob.objects.filter(provider="workatastartup")
    assert jobs.count() == 2
    assert all(job.score > 0 for job in jobs)
    # Founder association proposed for outreach (never sent automatically).
    assoc = OutreachCompanyAssociation.objects.filter(company=finku)
    assert assoc.exists()
    assert all(a.status == "proposed" for a in assoc)
    assert all(a.strategy == "founder" for a in assoc)


@pytest.mark.django_db
def test_failed_enrichment_is_resumable(finku, monkeypatch):
    monkeypatch.setattr(
        orch,
        "enrich_company",
        lambda company: SimpleNamespace(
            status="failed", error="homepage_fetch_failed: connection refused",
            careers_url=None, ats_provider=None, ats_identifier=None, ats_supported=False,
        ),
    )
    monkeypatch.setattr(orch, "candidates_from_people_store", lambda *a, **k: [])
    run = orch.advance(finku)
    assert run.state == "enrichment_failed"
    assert run.status == "blocked"
    assert "connection refused" in (run.error or "")
    # Fix the failure and resume — same run row advances.
    mock_enrichment_succeeded(monkeypatch)
    run2 = orch.advance(finku)
    assert run2.pk == run.pk
    assert run2.state == "target_ready"
    assert run2.status == "succeeded"


@pytest.mark.django_db
def test_rejected_company_stops_at_qualification(finku, monkeypatch):
    mock_enrichment_succeeded(monkeypatch)
    # Isolate a clearly irrelevant role in place.
    CompanyJobOpportunity.objects.filter(company=finku).update(
        normalized_title="account executive", title="Account Executive"
    )
    run = orch.advance(finku)
    assert run.state == "rejected"
    assert run.finished_at is not None


@pytest.mark.django_db
def test_company_without_opportunities_goes_manual_review(finku, monkeypatch):
    mock_enrichment_succeeded(monkeypatch)
    CompanyJobOpportunity.objects.filter(company=finku).update(status="expired")
    run = orch.advance(finku)
    assert run.state == "manual_review"
    assert run.status == "blocked"


@pytest.mark.django_db
def test_dry_run_persists_nothing(finku, monkeypatch):
    mock_enrichment_succeeded(monkeypatch)
    run = orch.advance(finku, dry_run=True)
    assert run.state == "target_ready"  # computed in memory
    assert CompanyTargetingRun.objects.count() == 0
    assert OutreachCompanyAssociation.objects.count() == 0


@pytest.mark.django_db
def test_advance_is_idempotent_on_terminal_run(finku, monkeypatch):
    mock_enrichment_succeeded(monkeypatch)
    first = orch.advance(finku)
    event_count = first.events.count()
    second = orch.advance(finku)
    assert second.pk == first.pk
    assert second.events.count() == event_count


@pytest.mark.django_db
def test_start_or_resume_creates_single_run(finku):
    run1 = orch.start_or_resume(finku)
    run2 = orch.start_or_resume(finku)
    assert run1.pk == run2.pk
