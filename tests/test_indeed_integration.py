"""Indeed integration tests: fixture parsing, pure helpers, browser flows.

- Static parsing uses the real ``indeed.html`` SERP fixture at repo root.
- Browser flows use the FakePage harness (no network, no live submit).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from apps.jobboards.boards.base import BoardContext
from apps.jobboards.search import JobCard

import apps.jobboards.boards.indeed as indeed_mod
from apps.jobboards.boards.indeed import IndeedApplyFlow, IndeedBoard

from fakes import FakeContext, FakeElement, FakePage

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE = REPO_ROOT / "indeed.html"

FILL_SELECTOR = (
    "input[type='text'], input[type='email'], input[type='tel'], "
    "input[type='url'], input:not([type]), textarea, select"
)
BUTTON_SELECTOR = "button, a[role='button'], input[type='submit']"


def make_ctx(profile=None, elements=None, auto_submit=False, max_steps=3):
    context = FakeContext(elements=elements or {})
    return BoardContext(
        context=context,
        profile=profile or {},
        search_config={},
        auto_submit=auto_submit,
        max_agent_steps=max_steps,
    )


def fixture_html() -> str:
    assert FIXTURE.exists(), f"missing fixture: {FIXTURE}"
    return FIXTURE.read_text(encoding="utf-8", errors="ignore")


# ============================================================
# Static HTML parsing (real fixture)
# ============================================================


class TestFixtureParsing:
    def test_fixture_is_serp_with_16_cards(self):
        rows = indeed_mod.parse_search_html(fixture_html(), keyword="software")
        assert len(rows) == 16

    def test_first_card_fields(self):
        rows = indeed_mod.parse_search_html(fixture_html(), keyword="software")
        first = rows[0]
        assert first["job_id"] == "89c2ae5dad4a60e7"
        assert first["title"] == "Entry Level Software Freshers"
        assert "Qaroo" in first["company"]
        assert "Coimbatore" in first["location"]
        assert "15,000" in first["salary"] and "30,000" in first["salary"]
        assert first["url"] == (
            "https://www.indeed.com/viewjob?jk=89c2ae5dad4a60e7"
        )

    def test_sponsored_cards_resolve_via_data_jk(self):
        rows = indeed_mod.parse_search_html(fixture_html())
        ids = [row["job_id"] for row in rows]
        # Sponsored /pagead/clk cards carry no jk= in href; data-jk only.
        assert "1ea7bac3dba3bcb0" in ids
        assert "c69fba89c42cbf69" in ids
        assert len(set(ids)) == len(ids)

    def test_reprocessing_is_stable(self):
        html = fixture_html()
        first = indeed_mod.parse_search_html(html)
        second = indeed_mod.parse_search_html(html)
        assert [row["job_id"] for row in first] == [
            row["job_id"] for row in second
        ]

    def test_card_dict_to_job_maps_model(self):
        rows = indeed_mod.parse_search_html(fixture_html(), keyword="software")
        job = indeed_mod.card_dict_to_job(rows[0], keyword="software")
        assert isinstance(job, JobCard)
        assert job.job_id == "89c2ae5dad4a60e7"
        assert job.search_keyword == "software"
        assert job.parsed_salary is not None and job.parsed_salary > 0

    def test_malformed_cards_rejected(self):
        assert indeed_mod.card_dict_to_job({"job_id": "", "title": ""}) is None
        assert indeed_mod.card_dict_to_job({"job_id": "x", "title": ""}) is None


# ============================================================
# Pure helpers
# ============================================================


class TestPureHelpers:
    def test_job_id_from_rc_clk(self):
        assert (
            indeed_mod.job_id_from_href("/rc/clk?jk=abc123&bb=xyz") == "abc123"
        )

    def test_job_id_from_viewjob(self):
        assert (
            indeed_mod.job_id_from_href("/viewjob?jk=xyz-99") == "xyz-99"
        )

    def test_pagead_href_has_no_id_but_data_jk_wins(self):
        assert indeed_mod.job_id_from_href("/pagead/clk?mo=r&ad=xyz") is None
        assert (
            indeed_mod.extract_job_id("/pagead/clk?mo=r&ad=xyz", "jkid1234")
            == "jkid1234"
        )

    def test_canonical_url_strips_tracking(self):
        assert indeed_mod.normalize_job_url("/rc/clk?jk=abc123&bb=1", "abc123") == (
            "https://www.indeed.com/viewjob?jk=abc123"
        )

    def test_search_url_pagination(self):
        assert indeed_mod.build_search_url("qa", "Berlin", 1) == (
            "https://www.indeed.com/jobs?q=qa&l=Berlin"
        )
        assert "start=20" in indeed_mod.build_search_url("qa", "Berlin", 3)

    def test_state_detectors(self):
        assert indeed_mod.is_challenge_text("Please verify you are human", "")
        assert indeed_mod.is_expired_text("This job has expired")
        assert indeed_mod.is_already_applied_text("You already applied")
        assert indeed_mod.is_success_text("Your application has been submitted")

    def test_external_url_classification(self):
        assert indeed_mod.is_external_application_url(
            "https://smartapply.indeed.com/beta/apply?x=1"
        ) is False
        assert indeed_mod.is_external_application_url(
            "https://www.indeed.com/viewjob?jk=abc"
        ) is False
        assert indeed_mod.is_external_application_url(
            "https://boards.greenhouse.io/acme/jobs/1"
        ) is True


# ============================================================
# Live-DOM card parsing with real-DOM-shaped fakes
# ============================================================


def real_dom_card(job_id, title, company="DataCo", href=None, location="SF"):
    link = FakeElement(
        tag="a",
        attrs={"href": href or "/pagead/clk?mo=r&ad=xyz", "data-jk": job_id},
        text=title,
    )
    children = {
        "a.jcs-JobTitle": [link],
        "span[data-testid='company-name']": [FakeElement(tag="span", text=company)],
        "div[data-testid='text-location']": [
            FakeElement(tag="div", text=location)
        ],
    }
    return FakeElement(tag="div", text="", children=children)


class TestLiveDomParsing:
    def test_parse_card_prefers_data_jk(self):
        ctx = make_ctx()
        board = IndeedBoard(ctx)
        entry = board._parse_card(real_dom_card("spon1234", "Backend Engineer"))
        assert entry is not None
        assert entry["job_id"] == "spon1234"
        assert entry["title"] == "Backend Engineer"
        assert entry["company"] == "DataCo"

    def test_stream_jobs_normalizes_and_dedupes(self):
        cards = [
            real_dom_card("dupid1234", "Role A"),
            real_dom_card("dupid1234", "Role A"),
            real_dom_card("other5678", "Role B"),
        ]
        ctx = make_ctx(elements={"div.job_seen_beacon": cards})
        board = IndeedBoard(ctx)
        jobs = list(board.stream_jobs(keywords=["x"], location="y"))
        assert [job.job_id for job in jobs] == ["dupid1234", "other5678"]
        assert jobs[0].url == "https://www.indeed.com/viewjob?jk=dupid1234"


# ============================================================
# Browser apply flows
# ============================================================


def listing_with_apply(extra_elements=None, apply_target=None):
    """A listing page whose Apply button optionally navigates/opens pages."""
    elements = dict(extra_elements or {})

    def _on_click():
        if apply_target is not None:
            apply_target()

    apply_btn = FakeElement(tag="button", text="Apply Now", on_click=_on_click)
    elements["#indeedApplyButton"] = [apply_btn]
    page = FakePage(elements=elements, url="https://www.indeed.com/viewjob?jk=abc123")
    return page, apply_btn


class TestApplyFlows:
    def test_same_tab_dry_run(self):
        submit = FakeElement(tag="button", text="Submit Application")
        body = FakeElement(tag="body", text="job posting body")
        page, apply_btn = listing_with_apply(
            {"body": [body], BUTTON_SELECTOR: [submit]}
        )
        ctx = make_ctx()
        ctx.context.pages.append(page)
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status == "dry_run"
        assert apply_btn.clicks == 1
        assert submit.clicks == 0

    def test_new_tab_captured_and_used(self):
        form_page = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="smartapply form")],
                BUTTON_SELECTOR: [FakeElement(tag="button", text="Submit")],
            },
            url="https://smartapply.indeed.com/beta/apply?jk=abc123",
        )
        ctx = make_ctx()
        page, _ = listing_with_apply()
        ctx.context.pages.append(page)

        def _open():
            ctx.context.pages.append(form_page)

        page.elements["#indeedApplyButton"][0].on_click = _open
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        # Submit found on the NEW page, dry-run held.
        assert result.status == "dry_run"
        assert result.application_url.startswith("https://smartapply.indeed.com")
        # Original listing page still open for recovery.
        assert page.closed is False

    def test_apply_click_failure_skips(self):
        ctx = make_ctx()
        ctx.context.pages.append(FakePage(url="https://www.indeed.com/jobs?q=x"))
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="z", title="T", company="C",
                    url="https://www.indeed.com/jobs?q=x")
        )
        assert result.status == "skipped"

    def test_new_tab_closed_is_failure_not_success(self):
        dead = FakePage(url="https://smartapply.indeed.com/x")
        dead.closed = True
        ctx = make_ctx()
        page, _ = listing_with_apply()
        ctx.context.pages.append(page)
        page.elements["#indeedApplyButton"][0].on_click = lambda: (
            ctx.context.pages.append(dead)
        )
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status == "failed"
        assert "closed" in result.note.lower()

    def test_external_ats_routed_not_errored(self):
        ctx = make_ctx()
        page, _ = listing_with_apply()
        ctx.context.pages.append(page)

        def _go_external():
            page.url = "https://boards.greenhouse.io/acme/jobs/123"

        page.elements["#indeedApplyButton"][0].on_click = _go_external
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status == "external_application"
        assert "greenhouse" in result.note.lower()

    def test_nested_second_page_followed(self):
        first = FakePage(
            elements={"body": [FakeElement(tag="body", text="step 1")]},
            url="https://smartapply.indeed.com/step1",
        )
        second = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="step 2")],
                BUTTON_SELECTOR: [FakeElement(tag="button", text="Submit")],
            },
            url="https://smartapply.indeed.com/step2",
        )
        ctx = make_ctx()
        page, _ = listing_with_apply()
        ctx.context.pages.append(page)

        state = {"n": 0}

        def _open_chain():
            # First Apply opens tab 1; the flow's progress loop then
            # observes tab 2 as a nested page.
            if state["n"] == 0:
                ctx.context.pages.append(first)
                ctx.context.pages.append(second)
            state["n"] += 1

        page.elements["#indeedApplyButton"][0].on_click = _open_chain
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status in ("dry_run", "needs_review", "failed")
        # Must be associated with an application page, not the SERP.
        assert "indeed.com" in (result.application_url or "")

    def test_unknown_required_field_pauses(self):
        required = FakeElement(
            tag="input",
            attrs={"placeholder": "visa sponsorship status", "required": "true"},
            text="",
            value="",
        )
        body = FakeElement(tag="body", text="screening questions")
        page, _ = listing_with_apply(
            {"body": [body], FILL_SELECTOR: [required]}
        )
        ctx = make_ctx(profile={"email": "a@b.com"})
        ctx.context.pages.append(page)
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status == "needs_review"

    def test_challenge_blocks_without_solving(self):
        body = FakeElement(tag="body", text="Verify you are human captcha robot check")
        page = FakePage(
            elements={"body": [body]},
            url="https://www.indeed.com/viewjob?jk=abc123",
        )
        ctx = make_ctx()
        ctx.context.pages.append(page)
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status == "blocked"

    def test_already_applied_confirmed(self):
        body = FakeElement(tag="body", text="You already applied to this job")
        page = FakePage(
            elements={"body": [body]},
            url="https://www.indeed.com/viewjob?jk=abc123",
        )
        ctx = make_ctx()
        ctx.context.pages.append(page)
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert result.status == "applied"

    def test_submit_click_uncertain_is_unknown_not_applied(self):
        submit = FakeElement(tag="button", text="Submit")
        body = FakeElement(tag="body", text="review your application")
        page, _ = listing_with_apply(
            {"body": [body], BUTTON_SELECTOR: [submit]}
        )
        ctx = make_ctx(auto_submit=True)
        ctx.context.pages.append(page)
        result = IndeedBoard(ctx).apply_to_job(
            JobCard(job_id="abc123", title="T", company="C",
                    url="https://www.indeed.com/viewjob?jk=abc123")
        )
        assert submit.clicks == 1
        # No confirmation marker on the page: must not claim success.
        assert result.status in ("unknown", "failed")
        assert result.status != "applied"

    def test_correct_record_stays_with_correct_page(self):
        form_a = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="form A")],
                BUTTON_SELECTOR: [FakeElement(tag="button", text="Submit")],
            },
            url="https://smartapply.indeed.com/a",
        )
        ctx = make_ctx()
        page, _ = listing_with_apply()
        ctx.context.pages.append(page)
        page.elements["#indeedApplyButton"][0].on_click = lambda: (
            ctx.context.pages.append(form_a)
        )
        job = JobCard(job_id="abc123", title="Role A", company="CA",
                      url="https://www.indeed.com/viewjob?jk=abc123")
        result = IndeedBoard(ctx).apply_to_job(job)
        assert result.status == "dry_run"
        assert result.application_url == "https://smartapply.indeed.com/a"


class TestRegression:
    def test_registry_and_search_url_intact(self):
        from apps.jobboards.boards.base import get_board

        assert get_board("indeed") is IndeedBoard
        board = IndeedBoard(make_ctx())
        url = board._build_search_url("data engineer", "SF", 2)
        assert url.startswith(indeed_mod.SEARCH_BASE)
        assert "start=10" in url

    def test_save_button_never_treated_as_apply(self):
        flow = IndeedApplyFlow(FakePage(), make_ctx())
        page = FakePage(
            elements={
                BUTTON_SELECTOR: [FakeElement(tag="button", text="Save job")]
            }
        )
        assert flow._find_apply_control(page) is None
