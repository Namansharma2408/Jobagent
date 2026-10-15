"""Regression tests for LinkedIn discovery fixes.

Covers the Phase-1 root causes without a live browser:

- SEARCH_BASE must be /jobs/search/ (the /jobs/search-results/
  endpoint renders a single-job view).
- build_search_url must emit a verified `start` offset for pagination.
- Job-card parsing must recover title/company/location/Easy Apply
  signals (the old bare-link path dropped the company entirely).
- Company keys must normalise for diversity tracking.
- Application-method text classifiers must distinguish Easy Apply,
  external apply, closed jobs and auth states.
- detect_application_method must classify fake detail pages.
- main._filter_stream_kwargs must shield non-LinkedIn boards from
  LinkedIn-only parameters.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apps.jobboards import search as search_mod
from apps.jobboards.search import (
    JOB_CARD_SELECTOR,
    SEARCH_BASE,
    _card_to_job,
    _company_key,
    _extract_job_cards,
    _job_id_from_href,
    _parse_search_link,
    build_search_url,
)

from apps.applications.application_method import (
    AUTH_REQUIRED,
    CHECKPOINT,
    EASY_APPLY,
    EXTERNAL_APPLY,
    JOB_UNAVAILABLE,
    NO_APPLY_BUTTON,
    classify_auth_state,
    classify_unavailable,
    detect_application_method,
    is_easy_apply_signal,
    is_external_apply_signal,
)

from fakes import FakeElement, FakePage


class TestSearchEndpoint:
    def test_base_is_jobs_search(self):
        assert SEARCH_BASE == "https://www.linkedin.com/jobs/search/"

    def test_start_offset_emitted(self):
        url = build_search_url(
            "Python Developer", "India", ["Full-time"], False, start=25
        )
        assert "start=25" in url
        assert url.startswith(SEARCH_BASE)

    def test_no_start_by_default(self):
        url = build_search_url("Python Developer", "India", [], False)
        assert "start=" not in url

    def test_filters_preserved(self):
        url = build_search_url(
            "Python Developer",
            "India",
            ["Full-time"],
            False,
            experience_levels=["internship", "entry"],
            date_posted="week",
            workplace_types=["remote"],
            industries=["technology", "software"],
        )
        for token in ("f_JT=F", "f_WT=2", "f_E=1%2C2", "f_TPR=r604800"):
            assert token in url


class TestJobIdParsing:
    def test_view_href(self):
        assert (
            _job_id_from_href("https://www.linkedin.com/jobs/view/12345/")
            == "12345"
        )

    def test_current_job_id_param(self):
        assert (
            _job_id_from_href(
                "https://www.linkedin.com/jobs/search/?currentJobId=67890"
            )
            == "67890"
        )

    def test_garbage_returns_none(self):
        assert _job_id_from_href("https://example.com/nope") is None
        assert _job_id_from_href("") is None


class TestLegacyLinkParser:
    def test_basic_link_still_works(self):
        job = _parse_search_link(
            {
                "href": "https://www.linkedin.com/jobs/view/111/",
                "text": "Backend Engineer",
            },
            "python",
        )
        assert job is not None
        assert job.job_id == "111"
        assert job.title == "Backend Engineer"

    def test_empty_text_rejected(self):
        assert (
            _parse_search_link(
                {"href": "https://www.linkedin.com/jobs/view/111/"},
                "python",
            )
            is None
        )


class TestCurrentDomSearchResultsLinks:
    """Current LinkedIn DOM (Oct 2026 snapshots): obfuscated classes, no
    data-job-id, card anchors carry ?currentJobId=<id>."""

    def test_search_results_href_accepted(self):
        job = _parse_search_link(
            {
                "href": "https://www.linkedin.com/jobs/search-results/?currentJobId=4475143735&trackingId=xyz",
                "text": "Forward Deployed Engineer (Full-Stack Dev) Forward Deployed Engineer (Full-Stack Dev) Samuga • Coimbatore (On-site) You’d be a top applicant Posted 2 days ago 2 days ago",
            },
            "full stack",
        )
        assert job is not None
        assert job.job_id == "4475143735"
        assert job.title == "Forward Deployed Engineer (Full-Stack Dev)"
        assert job.company == "Samuga"
        assert job.url == "https://www.linkedin.com/jobs/view/4475143735/"

    def test_verified_badge_and_company_recovered(self):
        job = _parse_search_link(
            {
                "href": "https://www.linkedin.com/jobs/search-results/?currentJobId=4474851008&eBP=NON_CHARGEABLE_CHANNEL",
                "text": "Associate Engineer - AI services (Verified job) Associate Engineer - AI services NTT DATA, Inc. • Chennai You’d be a top applicant Posted 19 hours ago 19 hours ago · Be an early applicant",
            },
            "ai engineer",
        )
        assert job is not None
        assert job.job_id == "4474851008"
        assert job.title == "Associate Engineer - AI services"
        assert job.company == "NTT DATA, Inc."

    def test_single_title_fallback_keeps_job(self):
        job = _parse_search_link(
            {
                "href": "https://www.linkedin.com/jobs/search-results/?currentJobId=4439042198",
                "text": "MERN Stack Developer Patch Line Technologies • Indore Posted 3 months ago 3 months ago",
            },
            "mern",
        )
        assert job is not None
        assert job.job_id == "4439042198"
        assert "MERN Stack Developer" in job.title

    def test_unparseable_href_rejected(self):
        assert (
            _parse_search_link(
                {"href": "https://www.linkedin.com/jobs/search/", "text": "X"},
                "python",
            )
            is None
        )

    def test_split_doubled_card_text(self):
        from apps.jobboards.search import _split_doubled_card_text

        title, company = _split_doubled_card_text(
            "Software Engineer (Fullstack + React Native) Software Engineer (Fullstack + React Native) Heizen • Greater Hyderabad Area Posted 3 months ago 3 months ago"
        )
        assert title == "Software Engineer (Fullstack + React Native)"
        assert company == "Heizen"

    def test_link_selector_covers_current_dom(self):
        from apps.jobboards.search import JOB_LINK_SELECTOR

        assert "currentJobId" in JOB_LINK_SELECTOR
        assert "/jobs/view/" in JOB_LINK_SELECTOR


class TestCardParsing:
    def test_full_card(self):
        job = _card_to_job(
            {
                "job_id": "4463719158",
                "title": "Backend Developer (Remote)",
                "company": "Quik Hire Staffing",
                "location": "India (Remote)",
                "footer": "Backend Developer (Remote) | Quik Hire | Promoted",
            },
            "python developer",
        )
        assert job is not None
        assert job.job_id == "4463719158"
        assert job.title == "Backend Developer (Remote)"
        assert job.company == "Quik Hire Staffing"
        assert job.location == "India (Remote)"
        assert job.list_easy_apply is False
        assert job.url.endswith("/jobs/view/4463719158/")

    def test_easy_apply_flag_from_footer(self):
        job = _card_to_job(
            {
                "job_id": "4459931054",
                "title": "Frontend Developer",
                "company": "EcoRatings",
                "location": "Noida (On-site)",
                "footer": "Frontend Developer | EcoRatings | Easy Apply",
            },
            "frontend",
        )
        assert job is not None
        assert job.list_easy_apply is True

    def test_company_logo_suffix_stripped(self):
        job = _card_to_job(
            {
                "job_id": "1",
                "title": "Dev",
                "company": "UM IT Solutions logo",
                "location": "",
                "footer": "",
            },
            "x",
        )
        assert job is not None
        assert job.company == "UM IT Solutions"

    def test_invalid_cards_rejected(self):
        assert _card_to_job({"job_id": "abc", "title": "T"}, "x") is None
        assert _card_to_job({"job_id": "123", "title": "   "}, "x") is None
        assert _card_to_job({"job_id": "", "title": "T"}, "x") is None


class TestCompanyKey:
    def test_normalises(self):
        assert _company_key("  Quik Hire Staffing ") == "quik hire staffing"
        assert _company_key("ACME\tInc") == "acme inc"
        assert _company_key("") == ""


def _card_element(job_id, title, company, location, footer):
    title_el = FakeElement(
        tag="a", attrs={"aria-label": title}, text=title
    )
    company_el = FakeElement(tag="span", text=company)
    caption_el = FakeElement(tag="span", text=location)
    card = FakeElement(
        tag="div",
        attrs={"data-job-id": job_id},
        text=footer,
        children={
            "a.job-card-container__link": [title_el],
            ".artdeco-entity-lockup__subtitle": [company_el],
            ".artdeco-entity-lockup__caption": [caption_el],
        },
    )
    # .first on nested locators must resolve; FakeElement.locator
    # already returns FakeLocator whose .first is the element itself.
    return card


class TestExtractJobCards:
    def test_cards_extracted_with_company(self):
        page = FakePage(
            elements={
                JOB_CARD_SELECTOR: [
                    _card_element(
                        "111",
                        "Backend Developer (Remote)",
                        "Quik Hire Staffing",
                        "India (Remote)",
                        "Backend Developer (Remote) | Quik Hire | Promoted",
                    ),
                    _card_element(
                        "222",
                        "Frontend Developer",
                        "EcoRatings",
                        "Noida (On-site)",
                        "Frontend Developer | EcoRatings | Easy Apply",
                    ),
                ]
            },
            url="https://www.linkedin.com/jobs/search/?keywords=x",
        )
        raw = _extract_job_cards(page)
        assert len(raw) == 2
        assert raw[0]["job_id"] == "111"
        assert raw[1]["job_id"] == "222"

        jobs = [_card_to_job(card, "kw") for card in raw]
        assert jobs[0].company == "Quik Hire Staffing"
        assert jobs[1].list_easy_apply is True

    def test_no_cards_returns_empty(self):
        page = FakePage(url="https://www.linkedin.com/jobs/search/")
        assert _extract_job_cards(page) == []


class TestMethodClassifiers:
    def test_closed_job_terms(self):
        assert (
            classify_unavailable("This job is no longer accepting applications")
            == "no longer accepting applications"
        )
        assert classify_unavailable("Great new role, apply now!") is None

    def test_auth_states(self):
        assert (
            classify_auth_state("https://www.linkedin.com/login") == AUTH_REQUIRED
        )
        assert (
            classify_auth_state(
                "https://www.linkedin.com/checkpoint/challenge/"
            )
            == CHECKPOINT
        )
        assert (
            classify_auth_state("https://www.linkedin.com/jobs/view/1/")
            is None
        )

    def test_easy_apply_signal(self):
        assert is_easy_apply_signal("Easy Apply", "") is True
        assert (
            is_easy_apply_signal("", "Easy Apply to this job") is True
        )
        assert is_easy_apply_signal("Apply", "Apply on company website") is False
        assert is_easy_apply_signal("Save", "Save this job") is False

    def test_external_signal(self):
        assert is_external_apply_signal("Apply", "") is True
        assert (
            is_external_apply_signal("Save", "Save this job") is False
        )


def _method_page(url, body, buttons):
    return FakePage(
        elements={
            "body": [FakeElement(tag="body", text=body)],
            "button, a[href], [role='button']": buttons,
        },
        url=url,
    )


class TestDetectMethod:
    def test_easy_apply_page(self):
        btn = FakeElement(
            tag="button",
            attrs={"aria-label": "Easy Apply to this job"},
            text="Easy Apply",
        )
        page = _method_page(
            "https://www.linkedin.com/jobs/view/1/",
            "Frontend Developer | Easy Apply",
            [btn],
        )
        verdict = detect_application_method(page, timeout_ms=0)
        assert verdict.method == EASY_APPLY
        assert verdict.evidence

    def test_external_page(self):
        link = FakeElement(
            tag="a",
            attrs={
                "aria-label": "Apply on company website",
                "href": "https://example.com/apply",
            },
            text="Apply",
        )
        page = _method_page(
            "https://www.linkedin.com/jobs/view/2/",
            "Responses managed off LinkedIn",
            [link],
        )
        verdict = detect_application_method(page, timeout_ms=0)
        assert verdict.method == EXTERNAL_APPLY

    def test_closed_job(self):
        page = _method_page(
            "https://www.linkedin.com/jobs/view/3/",
            "Sorry, this job is no longer accepting applications.",
            [],
        )
        verdict = detect_application_method(page, timeout_ms=0)
        assert verdict.method == JOB_UNAVAILABLE

    def test_login_redirect(self):
        page = _method_page("https://www.linkedin.com/login", "", [])
        assert detect_application_method(page, timeout_ms=0).method == AUTH_REQUIRED

    def test_no_controls(self):
        page = _method_page(
            "https://www.linkedin.com/jobs/view/4/",
            "An interesting role with no buttons rendered.",
            [],
        )
        verdict = detect_application_method(page, timeout_ms=0)
        assert verdict.method == NO_APPLY_BUTTON
        assert "no" in verdict.evidence.lower()

    def test_similar_job_cards_never_match(self):
        # Regression: similar-job anchors contain long
        # "Title | Company | Location | Promoted | Easy Apply" text.
        # They must not classify as an apply path.
        card = FakeElement(
            tag="a",
            attrs={"href": "https://www.linkedin.com/jobs/view/9/"},
            text=(
                "Software Engineer Intern\n\nSentLogic\n\n"
                "Hyderabad (Remote)\n\nPromoted | Easy Apply"
            ),
        )
        page = _method_page(
            "https://www.linkedin.com/jobs/view/4/",
            "A role page with similar jobs listed.",
            [card],
        )
        verdict = detect_application_method(page, timeout_ms=0)
        assert verdict.method == NO_APPLY_BUTTON

    def test_removed_job_detected(self):
        page = _method_page(
            "https://www.linkedin.com/jobs/view/1/",
            "Unable to load the page | Job id provided may not be "
            "valid or the job posting has been removed.",
            [],
        )
        verdict = detect_application_method(page, timeout_ms=0)
        assert verdict.method == JOB_UNAVAILABLE


class TestFilterStreamKwargs:
    def test_linkedin_only_params_filtered_for_legacy_board(self):
        import main as main_mod

        class LegacyBoard:
            def stream_jobs(
                self, keywords=None, location=None, job_types=None,
                min_salary=0, max_pages_per_keyword=3,
            ):
                yield from ()

        filtered = main_mod._filter_stream_kwargs(
            LegacyBoard(),
            {
                "keywords": ["x"],
                "location": "India",
                "experience_levels": ["entry"],
                "max_jobs_per_company": 3,
            },
        )
        assert filtered == {"keywords": ["x"], "location": "India"}

    def test_full_params_kept_for_linkedin_board(self):
        import main as main_mod
        from apps.jobboards.boards.base import BoardContext
        from apps.jobboards.boards.linkedin_board import LinkedInBoard
        from fakes import FakeContext

        board = LinkedInBoard(
            BoardContext(context=FakeContext(), profile={})
        )
        filtered = main_mod._filter_stream_kwargs(
            board,
            {
                "keywords": ["x"],
                "location": "India",
                "experience_levels": ["entry"],
                "max_jobs_per_company": 3,
                "max_jobs_to_discover": 50,
            },
        )
        assert filtered["experience_levels"] == ["entry"]
        assert filtered["max_jobs_per_company"] == 3
        assert filtered["max_jobs_to_discover"] == 50
