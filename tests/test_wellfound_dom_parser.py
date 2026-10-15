"""Tests for the Wellfound DOM parser pipeline.

Uses inline HTML fixtures (no network, no live Wellfound access).
"""

from __future__ import annotations

from apps.wellfound_dom.dom_parser import (
    parse_detail_html,
    parse_listing_html,
)
from apps.wellfound_dom.linkedin_extract import (
    canonical_linkedin_url,
    extract_linkedin_contacts,
)
from apps.wellfound_dom.normalizer import (
    detect_employment_type,
    detect_workplace,
    extract_skills,
    normalize_listing,
    parse_salary,
)
from apps.wellfound_dom.pipeline import build_job_dicts, description_completeness


def _card(href: str, title: str, location: str = "Remote", salary: str = "") -> str:
    salary_span = (
        f'<span class="styles_compensation__3JnvU">{salary}</span>'
        if salary
        else ""
    )
    return f"""
    <div data-test="StartupResult">
      <a href="/company/acme"><h2>Acme Corp</h2></a>
      <div class="styles_component__dBicB">
        <a class="styles_jobLink__US40J" href="{href}">
          <span class="styles_title__xpQDw">{title}</span>
          <span class="styles_detailsContainer__z4JUR">
            <span class="styles_locations__HHbZs">
              <span class="styles_location__O9Z62">{location}</span>
            </span>
            {salary_span}
          </span>
          <div class="styles_tags__c_S1s">Posted 1 day ago</div>
        </a>
      </div>
    </div>
    """


LISTING_HTML = (
    "<html><body>"
    + _card("/jobs/1111-backend-engineer", "Backend Engineer", "Remote only", "$80k – $120k")
    + _card("/jobs/2222-frontend-engineer", "Frontend Engineer", "Remote only", "$70k")
    + _card("/jobs/1111-backend-engineer", "Backend Engineer", "Remote only", "$80k – $120k")
    + """
    <div data-test="StartupResult" style="display:none">
      <a href="/jobs/3333-hidden-role" style="display:none">Hidden Role</a>
    </div>
    <a href="/jobs/home">Nav noise</a>
    <a href="https://wellfound.com/jobs/2222-frontend-engineer">Absolute dup</a>
    + """
    "</body></html>"
)


class TestListingParsing:
    def test_extracts_multiple_listings_and_dedupes(self):
        listings = parse_listing_html(LISTING_HTML)
        assert len(listings) == 2
        hrefs = {item.url for item in listings}
        assert hrefs == {
            "https://wellfound.com/jobs/1111-backend-engineer",
            "https://wellfound.com/jobs/2222-frontend-engineer",
        }

    def test_relative_links_are_normalized(self):
        listings = parse_listing_html(LISTING_HTML)
        for item in listings:
            assert item.url.startswith("https://wellfound.com/jobs/")

    def test_hidden_cards_and_nav_excluded(self):
        listings = parse_listing_html(LISTING_HTML)
        titles = {item.title for item in listings}
        assert "Hidden Role" not in titles
        assert "Nav noise" not in titles

    def test_company_and_salary_fields(self):
        listings = parse_listing_html(LISTING_HTML)
        by_id = {item.job_id: item for item in listings}
        assert by_id["1111-backend-engineer"].company == "Acme Corp"
        assert by_id["2222-frontend-engineer"].salary_text == "$70k"

    def test_malformed_html_does_not_raise(self):
        listings = parse_listing_html(
            "<div data-test='StartupResult'><a href='/jobs/99-x'><span>Broken"
        )
        assert isinstance(listings, list)

    def test_empty_html_yields_nothing(self):
        listings = parse_listing_html("")
        assert listings == []

    def test_job_without_title_is_skipped(self):
        listings = parse_listing_html(
            '<div data-test="StartupResult"><a href="/jobs/77-x"></a></div>'
        )
        assert listings == []


class TestNormalizer:
    def test_salary_parsing_range_and_single(self):
        assert parse_salary("$40k – $60k") == 50000
        assert parse_salary("$60k") == 60000
        assert parse_salary("") is None

    def test_workplace_detection(self):
        assert detect_workplace("Remote only") == "remote"
        assert detect_workplace("Hybrid") == "hybrid"
        assert detect_workplace("On-site") == "onsite"

    def test_employment_type(self):
        assert detect_employment_type("Full-time role") == "full-time"
        assert detect_employment_type("Internship") == "internship"
        assert detect_employment_type("") == ""

    def test_skill_extraction(self):
        skills = extract_skills("Python and React developer with Django, AWS, Docker")
        assert {"python", "react", "django", "aws", "docker"} <= set(skills)

    def test_normalize_listing_never_invents_fields(self):
        listings = parse_listing_html(LISTING_HTML)
        job = normalize_listing(listings[0], keywords=["backend"])
        assert job["title"] == "Backend Engineer"
        assert job["url"].endswith("1111-backend-engineer")
        assert "description" in job


class TestDetailParsing:
    DETAIL_HTML = """
    <html><head><title>Backend Engineer at Acme</title></head><body>
      <h1>Backend Engineer at Acme</h1>
      <h3>About Acme</h3>
      <div class="styles_description__36q7q">
        Build and maintain backend services in Python and Django.
        """ + ("Own payments infrastructure and mentor engineers. " * 40) + """
      </div>
      <label for="q1">Do you have work authorization in India?</label>
      <textarea id="q1" required maxlength="200"></textarea>
      <a href="https://www.linkedin.com/in/jane-recruiter">Jane Recruiter</a>
    </body></html>
    """

    def test_detail_description_extracted(self):
        detail = parse_detail_html(self.DETAIL_HTML, url="/jobs/1111-backend-engineer")
        assert len(detail.description) > 200
        assert "payments infrastructure" in detail.description

    def test_detail_questions_captured(self):
        detail = parse_detail_html(self.DETAIL_HTML, url="/jobs/1111-backend-engineer")
        prompts = [str(q.get("prompt", "")).lower() for q in detail.questions]
        assert any("work authorization" in prompt for prompt in prompts)
        q1 = next(q for q in detail.questions if q.get("id") == "q1")
        assert q1["required"] is True
        assert q1["max_chars"] == 200

    def test_completeness_marker(self):
        detail = parse_detail_html(self.DETAIL_HTML)
        assert description_completeness(detail.description) == "complete"
        assert description_completeness("short") == "partial"
        assert description_completeness("") == "unavailable"


class TestLinkedInExtraction:
    def test_profile_url_normalized(self):
        assert canonical_linkedin_url("https://LinkedIn.com/in/jane-recruiter/?trk=x") == (
            "https://www.linkedin.com/in/jane-recruiter"
        )

    def test_non_profile_urls_rejected(self):
        assert canonical_linkedin_url("https://www.linkedin.com/company/acme") == ""
        assert canonical_linkedin_url("https://example.com/in/x") == ""

    def test_contacts_extracted_once_and_no_name_inference(self):
        html = """
        <a href="https://www.linkedin.com/in/jane-recruiter">Jane</a>
        <a href="https://www.linkedin.com/in/jane-recruiter/">Jane again</a>
        <a href="https://www.linkedin.com/company/acme">Company</a>
        <a href="https://www.linkedin.com/jobs/view/123">Job</a>
        """
        contacts = extract_linkedin_contacts(html, company="Acme", source_job_id="1111")
        urls = [c.linkedin_url for c in contacts]
        assert urls == ["https://www.linkedin.com/in/jane-recruiter"]
        assert contacts[0].company == "Acme"
        assert contacts[0].source_job_id == "1111"


class TestPipelineBridge:
    def test_salary_converted_to_inr_for_floor_comparison(self):
        listings = parse_listing_html(LISTING_HTML)
        jobs, stats = build_job_dicts(listings, usd_to_inr=83.0)
        by_id = {j["external_job_id"]: j for j in jobs}
        backend = by_id["1111-backend-engineer"]
        # $80k-$120k -> INR min/max (annualized), used against the INR floor.
        assert backend["salary_min"] == 80000 * 83
        assert backend["salary_max"] == 120000 * 83
        assert backend["currency"] == "INR"

    def test_remote_flag_from_workplace(self):
        listings = parse_listing_html(LISTING_HTML)
        jobs, _ = build_job_dicts(listings)
        assert all(j["remote"] is True for j in jobs)

    def test_missing_detail_description_recorded_unavailable(self):
        listings = parse_listing_html(LISTING_HTML)
        jobs, stats = build_job_dicts(listings)
        assert stats["unavailable"] == 2
        for job in jobs:
            assert (
                job["source_metadata"]["description_completeness"] == "unavailable"
            )

    def test_detail_matched_by_job_id(self):
        listings = parse_listing_html(LISTING_HTML)
        detail = parse_detail_html(
            TestDetailParsing.DETAIL_HTML, url="/jobs/1111-backend-engineer"
        )
        jobs, stats = build_job_dicts(
            listings, details_by_job_id={detail.job_id: detail}
        )
        assert stats["detail_matched"] == 1
        backend = next(j for j in jobs if j["external_job_id"] == "1111-backend-engineer")
        assert backend["source_metadata"]["description_completeness"] == "complete"
        assert "payments infrastructure" in backend["description"]

    def test_never_fabricates_description(self):
        listings = parse_listing_html(LISTING_HTML)
        jobs, _ = build_job_dicts(listings)
        frontend = next(j for j in jobs if j["external_job_id"] == "2222-frontend-engineer")
        assert "payments infrastructure" not in frontend["description"]
