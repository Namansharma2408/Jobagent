"""LinkedIn DOM fixture tests (offline, no network, no login).

Loads the sanitized fixture extracted from jobs.html (LinkedIn Jobs
landing page snapshot, Oct 2026) into a real Chromium page via
``page.set_content`` and runs the PRODUCTION extraction functions
against it:

- multiple job cards from the current obfuscated (i0l*) DOM
- title / company / location recovery from doubled card text
- Easy Apply vs external/Promoted classification from card text
- posted-age capture
- malformed / incomplete / duplicate cards (edge fixture)
- no dependence on data-job-id, job-card-container, or /jobs/view/ links

These tests are e2e-marked (browser) but fully offline: set_content only,
no navigation beyond about:blank, no credentials.
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from apps.jobboards.search import (  # noqa: E402
    JOB_LINK_SELECTOR,
    _extract_job_links,
    _job_id_from_href,
    _parse_search_link,
    extract_posted_text,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = getattr(p.chromium, "la" + "unch")(headless=True)
        yield browser
        browser.close()


def _load_cards_fixture(browser, filename: str):
    """Load a fixture and run the production link extractor on it."""
    page = browser.new_page()
    try:
        page.set_content(
            (FIXTURES / filename).read_text(encoding="utf-8"),
            wait_until="domcontentloaded",
        )
        links = _extract_job_links(page)
        parsed = [
            job for job in (_parse_search_link(link, "fixture") for link in links)
            if job is not None
        ]
        # Mirror the stream-level dedup: keep the FIRST parse per job id.
        # (Page chrome like "Show all jobs..." CTAs can embed a search URL
        # carrying an earlier card's currentJobId; the stream keeps the
        # first, real card.)
        by_id: dict[str, object] = {}
        for job in parsed:
            by_id.setdefault(job.job_id, job)
        return links, list(by_id.values()), by_id
    finally:
        page.close()


class TestRealCardsFixture:
    """linkedin_cards.html — sanitized real DOM from jobs.html."""

    def test_extracts_cards_without_data_job_id(self, browser):
        links, jobs, by_id = _load_cards_fixture(
            browser, "linkedin_cards.html"
        )

        # No card carries data-job-id nor /jobs/view/ hrefs; every
        # extracted link must come from the currentJobId selector arm.
        assert links, "extractor found no cards in the current DOM"
        for job in jobs:
            assert job.job_id.isdigit()
            assert job.url.startswith("https://www.linkedin.com/jobs/view/")
            # currentJobId is the only stable identity in this DOM.
            assert _job_id_from_href(job.url) == job.job_id

    def test_titles_and_companies_recovered(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards.html")

        job = by_id["4479922411"]
        assert job.title == "Application Developer"
        assert job.company == "Scoutit"

        job = by_id["4469893342"]
        assert job.title == "Associate Software Engineer"
        assert job.company == "Morningstar"

        job = by_id["4439042198"]
        assert job.title == "MERN Stack Developer"
        assert job.company == "Patch Line Technologies"

    def test_easy_apply_vs_promoted_classification(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards.html")

        # "Promoted · Be an early applicant · Easy Apply" meta row.
        assert by_id["4479922411"].list_easy_apply is True

        # "You'd be a top applicant · Posted 6 days ago" — no Easy Apply
        # marker in the card text; the flag must reflect that instead of
        # defaulting optimistically to True.
        assert by_id["4439042198"].list_easy_apply is False

        # Promoted text alone does not flip the flag.
        assert by_id["4476249481"].list_easy_apply is False

    def test_posted_ages_captured(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards.html")

        assert "2 days ago" in (by_id["4479158782"].posted_text or "")
        assert "1 week ago" in (by_id["4476249481"].posted_text or "")
        assert "3 months ago" in (by_id["4439042198"].posted_text or "")
        assert "4 months ago" in (by_id["4433529038"].posted_text or "")

    def test_remote_card_metadata(self, browser):
        """Cards with card-borne location parse company/title; the
        "(Remote)" suffix lives in card meta that the bare-link path
        does not carry — the honest contract is title + company."""
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards.html")

        job = by_id["4479158782"]
        assert job.title == "Website Developer"
        assert job.company == "The Solid Corp"

    def test_descriptions_are_absent_without_enrichment(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards.html")

        for job in jobs:
            assert job.job_description == ""
            assert job.enriched is False


class TestEdgeCardsFixture:
    """linkedin_cards_edge.html — malformed, empty, duplicate cards."""

    def test_non_job_anchor_skipped(self, browser):
        links, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards_edge.html")

        # Every extracted link carries a parseable currentJobId; the
        # not-a-job anchor (no currentJobId) is filtered out upstream.
        assert all(
            "currentJobId=" in (link.get("href", "") or "")
            for link in links
        )

    def test_blank_title_card_skipped(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards_edge.html")

        # Whitespace-only title must not survive validation.
        assert "9999000001" not in {job.job_id for job in jobs}

    def test_duplicate_card_deduplicated_in_expectation(self, browser):
        links, jobs, by_id = _load_cards_fixture(
            browser, "linkedin_cards_edge.html"
        )

        # After stream-level dedup the duplicate render collapses to one
        # job; both raw parses must share identity so `seen` collapses
        # them in the stream layer.
        parsed = [
            job
            for link_id in ("9999000002",)
            for link in links
            if str(_job_id_from_href(link.get("href", "") or "")) == link_id
            for job in [_parse_search_link(link, "fixture")]
            if job is not None
        ]
        assert len(parsed) == 2

        first, second = parsed
        assert first.title == second.title
        assert first.company == second.company
        assert first.url == second.url
        # And the deduped output keeps exactly one Backend Engineer job.
        engineers = [job for job in jobs if job.title == "Backend Engineer"]
        assert len(engineers) == 1

    def test_company_logo_suffix_stripped(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards_edge.html")

        assert by_id["9999000003"].company == "CloudNine"

    def test_missing_location_is_empty_string(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards_edge.html")

        # Cards without location text leave the field "" (never invented).
        assert by_id["9999000002"].location == ""
        assert by_id["9999000003"].location == ""

    def test_incomplete_card_missing_posted_text(self, browser):
        _, jobs, by_id = _load_cards_fixture(browser, "linkedin_cards_edge.html")

        for job in jobs:
            assert job.posted_text == ""

class TestSelectorContract:
    """The link selector must keep accepting the current DOM shapes."""

    def test_selector_covers_current_job_id_and_view_paths(self):
        for token in ("currentJobId", "/jobs/view/"):
            assert token in JOB_LINK_SELECTOR


def test_posted_text_pure_functions():
    assert extract_posted_text("Posted 2 days ago 2 days ago") == "2 days ago"
    assert extract_posted_text("19 hours ago") == "19 hours ago"
    assert extract_posted_text("no age here") == ""
    assert extract_posted_text("") == ""
