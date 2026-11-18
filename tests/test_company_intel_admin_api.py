"""Admin API + dashboard smoke tests for company intelligence."""

from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from apps.company_intel.discovery import record_sighting, resolve_company
from apps.company_intel.models import CompanySource
from apps.company_intel.opportunities import ingest_waas_jobs
from apps.company_intel.qualification import qualify_company
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures" / "company_intel"


def fixture_fetch(name: str):
    payload = (FIXTURES / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch


@pytest.fixture
def waas_company(db):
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


@pytest.fixture
def staff_client(db):
    User = get_user_model()
    user = User.objects.create_superuser(
        username="ci-admin", password="ci-admin-password", email="ci@example.com"
    )
    client = Client()
    client.force_login(user)
    return client


@pytest.mark.django_db
def test_overview_endpoint_reports_real_data(waas_company, staff_client):
    qualify_company(waas_company)
    response = staff_client.get("/admin/api/company-intel/overview/")
    assert response.status_code == 200
    data = response.json()
    for key in (
        "tracked_companies", "actively_hiring", "verified_hiring",
        "qualifications", "needs_enrichment", "recent", "priority_queue",
        "sources", "run_states",
    ):
        assert key in data
    assert data["tracked_companies"] >= 1
    assert data["verified_hiring"] >= 1
    assert isinstance(data["recent"], list)


@pytest.mark.django_db
def test_explorer_filters_by_batch(waas_company, staff_client):
    response = staff_client.get("/admin/api/company-intel/explorer/?batch=W22")
    assert response.status_code == 200
    data = response.json()
    assert any(row["name"] == "Finku" for row in data["companies"])
    response = staff_client.get("/admin/api/company-intel/explorer/?batch=S99")
    assert all(row["name"] != "Finku" for row in response.json()["companies"])


@pytest.mark.django_db
def test_detail_endpoint_full_shape(waas_company, staff_client):
    qualify_company(waas_company)
    response = staff_client.get(f"/admin/api/company-intel/detail/{waas_company.pk}/")
    assert response.status_code == 200
    data = response.json()
    assert data["company"]["name"] == "Finku"
    assert data["sources"], "expected source provenance rows"
    assert data["enrichment"] is None  # not enriched yet
    assert data["qualification"]["status"] in {
        "priority_a", "priority_b", "review_required", "rejected",
    }
    assert len(data["opportunities"]) == 2
    assert data["targeting_run"] is None


@pytest.mark.django_db
def test_detail_endpoint_404_for_unknown_company(staff_client):
    import uuid

    response = staff_client.get(f"/admin/api/company-intel/detail/{uuid.uuid4()}/")
    assert response.status_code == 404


@pytest.mark.django_db
def test_dashboard_page_renders_company_section(staff_client):
    response = staff_client.get("/admin/")
    assert response.status_code == 200
    content = response.content.decode()
    assert "Company Intelligence (YC)" in content
    assert "/admin/api/company-intel/overview/" in content
