"""Parser/adapter tests for the Work at a Startup (YC) source.

Fixtures are sanitized derivatives of real captures (see
tests/fixtures/company_intel/). No network, no browser.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.company_intel.sources.base import (
    SourceAccessBlocked,
    SourceError,
)
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter

FIXTURES = Path(__file__).parent / "fixtures" / "company_intel"


def fixture_fetch(name: str):
    payload = (FIXTURES / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch


# ----------------------------------------------------------------------
# Directory parsing
# ----------------------------------------------------------------------


def test_directory_lists_all_captured_companies():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    page = adapter.list_directory()
    slugs = [c.slug for c in page.companies]
    assert len(slugs) == 8
    assert {"finku", "fleetworks", "codingal", "cytera-cellworks"} <= set(slugs)
    # Pagination mechanism was not present in the capture: never invented.
    assert page.next_cursor is None
    assert page.incomplete is True
    assert page.notes and "pagination_unverified" in page.notes[0]


def test_directory_company_fields():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    page = adapter.list_directory()
    finku = next(c for c in page.companies if c.slug == "finku")
    assert finku.name == "Finku"
    assert finku.batch == "W22"
    assert finku.team_size == 20
    assert finku.stage == "Seed"
    assert finku.location == "Jakarta, Indonesia"
    assert finku.one_liner == "AI powered personal finance app for Indonesia"
    assert finku.website_display == "finku.id"
    assert "Financial Technology and Services" in finku.sectors
    assert finku.is_hiring is True
    assert finku.profile_url.endswith("/companies/finku")


def test_directory_jobs_grouped_under_company():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    page = adapter.list_directory()
    finku = next(c for c in page.companies if c.slug == "finku")
    job_ids = {j.source_job_id for j in finku.jobs}
    assert job_ids == {"103601", "48913"}
    ml = next(j for j in finku.jobs if j.source_job_id == "48913")
    assert ml.title == "Sr Machine Learning Engineer"
    assert ml.employment_type == "Fulltime"
    assert ml.visa and "Visa Not Required" in ml.visa
    assert ml.min_experience == "3+ Years"
    assert ml.location and "Jakarta" in ml.location
    # Remote is detectable from the location segment.
    erad = next(c for c in page.companies if c.slug == "erad")
    assert any("Remote" in (j.location or "") for j in erad.jobs)


def test_directory_jobs_salary_and_visa_classification():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    page = adapter.list_directory()
    garage = next(c for c in page.companies if c.slug == "garage-2")
    sponsored = [j for j in garage.jobs if j.visa == "Will Sponsor"]
    assert sponsored, "expected salary/visa segments to be classified"
    assert all(j.salary_text for j in sponsored)
    # Experience pattern, not equity, is picked up as separate fields.
    inferedge = next(c for c in page.companies if c.slug == "inferedge")
    assert any(j.equity_text for j in inferedge.jobs)


def test_directory_limit_truncates():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    assert len(adapter.list_directory(limit=2).companies) == 2


def test_directory_rejects_cursor():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
    with pytest.raises(SourceError) as exc:
        adapter.list_directory(cursor="page-2")
    assert exc.value.kind == "unsupported_cursor"


# ----------------------------------------------------------------------
# Company detail parsing
# ----------------------------------------------------------------------


def test_company_detail_parsed_from_data_page():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    assert sighting.name == "Finku"
    assert sighting.batch == "W22"
    assert sighting.website == "http://finku.id"
    assert sighting.website_display == "finku.id"
    assert sighting.team_size == 20
    assert sighting.is_hiring is True
    assert sighting.country == "ID"
    assert sighting.sectors[0] == "Financial Technology and Services"
    assert sighting.profile_url.endswith("/companies/finku")


def test_company_detail_founders_have_linkedin_urls():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    assert len(sighting.founders) == 1
    founder = sighting.founders[0]
    assert founder.name == "Reinaldo Tendean"
    assert founder.linkedin_url == "https://www.linkedin.com/in/reinaldo-tendean/"


def test_company_detail_jobs_with_ids_and_urls():
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("company.html"))
    sighting = adapter.get_company_details("finku")
    assert {j.source_job_id for j in sighting.jobs} == {"103601", "48913"}
    ml = next(j for j in sighting.jobs if j.source_job_id == "48913")
    assert ml.url == "https://www.workatastartup.com/jobs/48913"
    assert ml.state == "visible"
    assert ml.title == "Sr Machine Learning Engineer"
    assert "MySQL" in ml.skills
    assert ml.salary_min is None  # Waas uses 0 for "not disclosed"
    assert ml.remote == "yes"
    assert ml.employment_type == "Full-time"
    assert ml.hiring_manager_name == "Bertha Permatasari"
    assert ml.updated_at == "10/19/2026"


def test_job_detail_page_yields_company_full_fallback():
    """Job pages embed the same full record under props.companyFull."""
    adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("job.html"))
    sighting = adapter.get_company_details("48913")
    assert sighting.name == "Finku"
    assert sighting.batch == "W22"
    assert {j.source_job_id for j in sighting.jobs} == {"103601", "48913"}


def test_company_detail_missing_data_page_raises():
    adapter = WorkAtAStartupAdapter(fetch=lambda _url: "<html><body>nope</body></html>")
    with pytest.raises(SourceError) as exc:
        adapter.get_company_details("finku")
    assert exc.value.kind == "parse_failed"


def test_signin_page_is_detected_as_blocked_not_parsed():
    signin = "<html><head><title>Sign in to Work at a Startup</title></head><body>login form</body></html>"
    adapter = WorkAtAStartupAdapter(fetch=lambda _url: signin)
    with pytest.raises(SourceAccessBlocked) as exc:
        adapter.list_directory()
    assert exc.value.kind == "auth_required"


def test_block_page_with_captcha_title_detected():
    blocked = "<html><head><title>Attention Required! | Cloudflare</title></head><body>captcha</body></html>"
    adapter = WorkAtAStartupAdapter(fetch=lambda _url: blocked)
    with pytest.raises(SourceAccessBlocked):
        adapter.list_directory()


def test_source_metadata_is_explicit_about_limits():
    metadata = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html")).source_metadata()
    assert metadata["auth_required"] is True
    assert metadata["pagination"] == "unverified"
    assert metadata["apply_route"] == "waas_authenticated"


def test_live_directory_inertia_component_is_recognized():
    from apps.company_intel.sources.waas_browser import (
        has_waas_directory_data_page,
    )
    import json

    html = (
        '<div id="app" data-page=\''
        + json.dumps({
            "component": "jobs/public/pages/CompaniesV3Page",
            "props": {},
        })
        + "'></div>"
    )

    assert has_waas_directory_data_page(
        html,
        "https://www.workatastartup.com/companies?tab=any",
    )

    assert not has_waas_directory_data_page(
        html,
        "https://www.workatastartup.com/login",
    )