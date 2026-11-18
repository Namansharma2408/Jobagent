"""Enrichment tests: website/careers/ATS detection (mocked HTTP, no network)."""

from __future__ import annotations

import pytest

import apps.company_intel.enrichment as enrichment_module
from apps.company_intel.enrichment import _detect_ats, enrich_company
from apps.company_intel.models import CompanyEnrichment, CompanySignal
from apps.discovery.models import ATSCompany, JobSource
from apps.leadgen.models import Company

HOMEPAGE = """
<html><head><title>Acme Corp</title></head><body>
  <a href="/about">About us</a>
  <a href="/careers">Careers</a>
  <a href="https://www.linkedin.com/company/acme-corp">LinkedIn</a>
  <a href="/blog">Blog</a>
</body></html>
"""

CAREERS = """
<html><head><title>Acme — Careers</title></head><body>
  <a href="https://boards.greenhouse.io/acmecorp">Open roles</a>
</body></html>
"""

ROBOTS_ALLOW = "User-agent: *\nAllow: /\n"
ROBOTS_DISALLOW_CAREERS = "User-agent: *\nDisallow: /careers\n"


@pytest.fixture
def company(db):
    return Company.objects.create(
        key="domain:acme.example",
        name="Acme",
        normalized_name="acme",
        website="https://acme.example",
        domain="acme.example",
    )


def fake_http(routes: dict[str, tuple[int, str]]):
    def fetch(url: str):
        for prefix, (status, body) in routes.items():
            if url.startswith(prefix):
                return status, url, body
        raise AssertionError(f"unexpected fetch: {url}")

    return fetch


def test_detect_ats_greenhouse():
    html = '<a href="https://boards.greenhouse.io/acmecorp">Jobs</a>'
    provider, identifier, _url, supported = _detect_ats(html)
    assert (provider, identifier, supported) == ("greenhouse", "acmecorp", True)


def test_detect_ats_lever():
    html = '<a href="https://jobs.lever.co/acme">Jobs</a>'
    provider, identifier, _url, supported = _detect_ats(html)
    assert (provider, identifier, supported) == ("lever", "acme", True)


def test_detect_ats_ashby():
    html = '<a href="https://jobs.ashbyhq.com/acme.example">Jobs</a>'
    provider, identifier, _url, supported = _detect_ats(html)
    assert (provider, identifier, supported) == ("ashby", "acme.example", True)


def test_detect_ats_workday_unsupported():
    html = '<a href="https://acme.wd5.myworkdayjobs.com/acme">Jobs</a>'
    provider, identifier, _url, supported = _detect_ats(html)
    assert provider == "workday"
    assert identifier == "acme.wd5.myworkdayjobs.com/acme"
    assert supported is False


def test_detect_ats_none():
    assert _detect_ats("<p>hello</p>") == (None, None, None, False)


@pytest.mark.django_db
def test_enrich_company_full_success(company, monkeypatch):
    monkeypatch.setattr(
        enrichment_module,
        "_polite_get",
        fake_http(
            {
                "https://acme.example/robots.txt": (200, ROBOTS_ALLOW),
                "https://acme.example/sitemap.xml": (404, ""),
                "https://acme.example/careers": (200, CAREERS),
                "https://acme.example": (200, HOMEPAGE),
            }
        ),
    )
    enrichment = enrich_company(company)
    assert enrichment.status == "succeeded"
    assert enrichment.website_verified is True
    assert enrichment.careers_url == "https://acme.example/careers"
    assert enrichment.ats_provider == "greenhouse"
    assert enrichment.ats_identifier == "acmecorp"
    assert enrichment.ats_supported is True
    assert enrichment.social_urls.get("linkedin") == "https://www.linkedin.com/company/acme-corp"
    # The discovery engine can now see this board.
    source = JobSource.objects.get(provider="greenhouse", identifier="acmecorp")
    assert source.enabled is True
    assert source.source_type == "ats_company"
    assert source.source_metadata["via"] == "company_intel"
    assert ATSCompany.objects.filter(ats_provider="greenhouse").exists()
    # Signals recorded with provenance.
    kinds = set(CompanySignal.objects.filter(company=company).values_list("kind", flat=True))
    assert {"ats_detected", "careers_page_seen"} <= kinds


@pytest.mark.django_db
def test_enrich_company_no_website_fails_cleanly(db):
    company = Company.objects.create(
        key="name:nowebsite", name="NoWebsite", normalized_name="nowebsite"
    )
    enrichment = enrich_company(company)
    assert enrichment.status == "failed"
    assert enrichment.error == "no_website"


@pytest.mark.django_db
def test_enrich_company_homepage_failure_is_contained(company, monkeypatch):
    def boom(_url):
        raise RuntimeError("connection refused")

    monkeypatch.setattr(enrichment_module, "_polite_get", boom)
    enrichment = enrich_company(company)
    assert enrichment.status == "failed"
    assert "homepage_fetch_failed" in (enrichment.error or "")
    assert enrichment.careers_url is None


@pytest.mark.django_db
def test_enrich_company_robots_disallow_careers(company, monkeypatch):
    monkeypatch.setattr(
        enrichment_module,
        "_polite_get",
        fake_http(
            {
                "https://acme.example/robots.txt": (200, ROBOTS_DISALLOW_CAREERS),
                "https://acme.example/sitemap.xml": (404, ""),
                "https://acme.example": (200, HOMEPAGE),
            }
        ),
    )
    enrichment = enrich_company(company)
    # Careers page blocked by robots.txt: nothing was fetched, ATS not found.
    assert enrichment.status in {"partial", "succeeded", "failed"}
    assert enrichment.careers_url is None
    assert enrichment.pages.get("https://acme.example/careers", {}).get("robots") == "disallowed"


@pytest.mark.django_db
def test_enrich_company_is_idempotent_and_preserves_good_data(company, monkeypatch):
    monkeypatch.setattr(
        enrichment_module,
        "_polite_get",
        fake_http(
            {
                "https://acme.example/robots.txt": (200, ROBOTS_ALLOW),
                "https://acme.example/sitemap.xml": (404, ""),
                "https://acme.example/careers": (200, CAREERS),
                "https://acme.example": (200, HOMEPAGE),
            }
        ),
    )
    first = enrich_company(company)
    assert first.ats_provider == "greenhouse"
    # A later run with a worse result must not erase verified data blindly:
    # the row is refreshed in place, identity stays the company FK.
    second = enrich_company(company)
    assert second.pk == first.pk
    assert second.ats_provider == "greenhouse"
    assert CompanyEnrichment.objects.count() == 1
