"""Contract tests for enrich_job_card (offline, no browser).

Mock boundary: only the module's own navigation and detail-extraction
seams (``_goto_search`` / ``extract_job_detail``) are stubbed. The
contract under test is enrich_job_card's merge + reporting behavior:

- description from detail → job merged, enriched=True
- protection signal on the detail page → card untouched
  (enriched=False, description cleared) AND surfaced via a
  CODE=DETAIL_PROTECTION diagnostic (never silently swallowed)
- empty detail extraction → card un-enriched, recorded anyway
- detail navigation failure → card untouched, CODE=DETAIL_NAV_FAILED
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import fakes  # noqa: E402

from apps.jobboards import search as search_mod  # noqa: E402
from apps.jobboards.search import JobCard  # noqa: E402


@pytest.fixture()
def page():
    return fakes.FakePage(url="https://www.linkedin.com/jobs/")


def _card():
    return JobCard(
        job_id="4480105745",
        title="Software Engineer",
        company="HRM Counsel",
        url="https://www.linkedin.com/jobs/view/4480105745/",
    )


def _detail(
    description="", posted="", applicants="", protection=None,
    company="", location="",
):
    return {
        "job_description": description,
        "posted_text": posted,
        "applicants_text": applicants,
        "protection_event": protection,
        "company": company,
        "location": location,
    }


@pytest.fixture()
def wired(monkeypatch):
    """Stub the two enrich seams; capture extract args."""
    captured = {}

    monkeypatch.setattr(
        search_mod,
        "_goto_search",
        lambda *args, **kwargs: True,
    )
    monkeypatch.setattr(
        search_mod,
        "extract_job_detail",
        lambda page, *, nav_timeout_ms, rate_limiter=None, job_title_hint="": (
            captured["detail"]
        ),
    )

    return captured


class TestHeaderMetaFromDetail:
    """Pure detail-header recovery (title-only anchor variant)."""

    BODY = (
        "0 notifications\nSkip to search\nSkip to main content\n"
        "Home My Network Jobs Messaging\nHRM Counsel\n"
        "Software Engineer\n"
        "India · 2 days ago · Over 100 applicants\n"
        "Promoted by hirer · No response\n"
        "About the job\nWe are looking for a skilled engineer"
    )

    def test_recover_company_location_following_title_line(self):
        meta = search_mod.header_meta_from_detail(
            self.BODY, "Software Engineer"
        )

        assert meta["company"] == "HRM Counsel"
        assert meta["location"] == "India"

    def test_no_title_line_yields_empty_fields(self):
        meta = search_mod.header_meta_from_detail(
            self.BODY, "Data Scientist"
        )

        assert meta == {"company": "", "location": ""}

    def test_meta_line_without_location_segment(self):
        body = "Some Corp\nMy Title\n3 days ago\nAbout the job"
        meta = search_mod.header_meta_from_detail(body, "My Title")

        assert meta["company"] == "Some Corp"
        assert meta["location"] == ""

    def test_empty_inputs_never_invent(self):
        assert search_mod.header_meta_from_detail("", "T") == {
            "company": "",
            "location": "",
        }
        assert search_mod.header_meta_from_detail("x", "") == {
            "company": "",
            "location": "",
        }


class TestEnrichJobCardContract:

    def test_description_merges_and_marks_enriched(
        self, page, wired, capsys
    ):
        wired["detail"] = _detail(
            description="Hello\n\nWorld",
            posted="2 days ago",
            applicants="100 applicants",
        )

        job = search_mod.enrich_job_card(
            page,
            _card(),
            rate_limiter=None,
        )

        assert job.enriched is True
        assert job.job_description == "Hello\n\nWorld"
        assert job.posted_text == "2 days ago"
        assert job.applicants_text == "100 applicants"

        out = capsys.readouterr().out
        assert "enriched job 4480105745" in out
        assert "description_chars=12" in out

    def test_protection_signal_never_silently_swallowed(
        self, page, wired, capsys
    ):
        wired["detail"] = _detail(
            description="should be discarded",
            posted="2 days ago",
            protection="login_challenge",
        )

        job = search_mod.enrich_job_card(
            page,
            _card(),
            rate_limiter=None,
        )

        # Card stays un-enriched: a protection signal on the detail
        # page must not leak partial extraction into the record.
        assert job.enriched is False
        assert job.job_description == ""

        out = capsys.readouterr().out
        assert "CODE=DETAIL_PROTECTION" in out
        assert "login_challenge" in out

    def test_empty_extraction_records_card_unenriched(
        self, page, wired, capsys
    ):
        wired["detail"] = _detail()

        job = search_mod.enrich_job_card(
            page,
            _card(),
            rate_limiter=None,
        )

        assert job.enriched is False
        assert job.job_description == ""

        out = capsys.readouterr().out
        assert "CODE=DETAIL_NO_DESCRIPTION" in out

    def test_title_only_card_backfills_company_from_detail(
        self, page, wired, capsys
    ):
        # Card came back with no company (title-only anchor variant).
        card = _card()
        card.company = ""
        card.location = ""

        wired["detail"] = _detail(
            description="Hello",
            posted="2 days ago",
            company="HRM Counsel",
            location="India",
        )

        job = search_mod.enrich_job_card(
            page,
            card,
            rate_limiter=None,
        )

        assert job.company == "HRM Counsel"
        assert job.location == "India"
        assert job.enriched is True

    def test_backfill_never_overwrites_list_data(self, page, wired, capsys):
        # Card already carried company/location — detail must not
        # clobber them, even if it disagrees.
        card = _card()
        card.company = "List Company"
        card.location = "List City"

        wired["detail"] = _detail(
            description="Hello",
            company="Detail Company",
            location="Detail City",
        )

        job = search_mod.enrich_job_card(
            page,
            card,
            rate_limiter=None,
        )

        assert job.company == "List Company"
        assert job.location == "List City"

    def test_navigation_failure_leaves_card_untouched(
        self, page, monkeypatch, capsys
    ):
        monkeypatch.setattr(
            search_mod, "_goto_search", lambda *a, **kw: False
        )
        # extract_job_detail must never even run.
        monkeypatch.setattr(
            search_mod,
            "extract_job_detail",
            lambda *a, **kw: pytest.fail(
                "extract must not run after nav failure"
            ),
        )

        job = search_mod.enrich_job_card(
            page,
            _card(),
            rate_limiter=None,
        )

        assert job.enriched is False
        assert job.job_description == ""

        out = capsys.readouterr().out
        assert "CODE=DETAIL_NAV_FAILED" in out
