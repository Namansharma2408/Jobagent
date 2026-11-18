"""Indeed board tests: authorization contract + offline parsing.

Live browser flows are guarded. Discovery is available only when the
operator explicitly enables authorized browser mode
(``JOBAGENT_INDEED_AUTHORIZED_BROWSER=1``); application submission
needs a second, separate switch that this repository never sets (see
``docs/indeed_integration.md``). These tests verify exactly two things:

1. every live entry point fails closed while the switch is off, and
2. the pure SERP parsing helpers keep working against the real offline
   ``indeed.html`` fixture.

The authorized-browser behaviour itself (session classification, detail
enrichment, discovery-only persistence) is covered by
``tests/test_indeed_browser_discovery.py`` and
``tests/test_indeed_discovery_persistence.py``.
"""

import inspect
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from apps.jobboards.boards.base import BoardContext
from apps.jobboards.search import JobCard

import apps.jobboards.boards.indeed as indeed_mod
from apps.jobboards.boards.indeed import (
    IndeedAccessBlocked,
    IndeedApplyFlow,
    IndeedBoard,
    assert_indeed_apply_authorized,
    assert_live_indeed_access_authorized,
)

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


def _job(**over):
    base = dict(
        job_id="abc123",
        title="Test Job",
        company="Acme",
        url="https://www.indeed.com/viewjob?jk=abc123",
    )
    base.update(over)
    return JobCard(**base)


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
# Offline DOM parsing with real-DOM-shaped fakes (pure, unguarded)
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

    def test_extract_cards_reads_page_objects(self):
        cards = [
            real_dom_card("dupid1234", "Role A"),
            real_dom_card("other5678", "Role B"),
        ]
        page = FakePage(elements={"div.job_seen_beacon": cards})
        entries = IndeedBoard(make_ctx())._extract_cards(page)
        assert [entry["job_id"] for entry in entries] == [
            "dupid1234",
            "other5678",
        ]
        assert entries[0]["title"] == "Role A"
        assert entries[0]["company"] == "DataCo"
        assert indeed_mod.normalize_job_url(
            entries[0]["href"], entries[0]["job_id"]
        ) == "https://www.indeed.com/viewjob?jk=dupid1234"


# ============================================================
# Fail-closed contract: every live entry point refuses up front
# ============================================================


class _ExplodingContext:
    """BrowserContext stand-in: any touch is a test failure.

    The guards run before ``_ensure_page()``, so a correct fail-closed
    implementation never reads a single attribute of the context.
    """

    def __getattr__(self, name):
        raise AssertionError(f"browser context touched during disabled run: {name}")


def _blocked_ctx():
    return BoardContext(
        context=_ExplodingContext(), profile={}, search_config={}
    )


class TestLiveAccessFailClosed:
    def test_login_blocked_before_browser_touch(self):
        board = IndeedBoard(_blocked_ctx())
        with pytest.raises(IndeedAccessBlocked, match="Terms of Service"):
            board.login()

    def test_stream_jobs_blocked_before_browser_touch(self):
        board = IndeedBoard(_blocked_ctx())
        with pytest.raises(IndeedAccessBlocked):
            list(board.stream_jobs(keywords=["x"], location="y"))

    def test_apply_to_job_blocked_before_browser_touch(self):
        board = IndeedBoard(_blocked_ctx())
        with pytest.raises(IndeedAccessBlocked):
            board.apply_to_job(_job())

    def test_apply_flow_entry_blocked_before_browser_touch(self):
        flow = IndeedApplyFlow(FakePage(), make_ctx())
        with pytest.raises(IndeedAccessBlocked):
            flow.run(_job())

    def test_guard_is_closed_without_the_explicit_switch(self, monkeypatch):
        # The discovery guard is fail-closed: without the explicit
        # operator switch it refuses every live entry point. The switch
        # is an environment decision, not a parameter, so no call site
        # can quietly enable it. Enabling it still does NOT enable
        # application submission (see test_indeed_browser_discovery.py).
        monkeypatch.delenv(
            "JOBAGENT_INDEED_AUTHORIZED_BROWSER", raising=False
        )
        assert inspect.signature(
            assert_live_indeed_access_authorized
        ).parameters == {}
        with pytest.raises(IndeedAccessBlocked):
            assert_live_indeed_access_authorized()

    def test_apply_guard_is_always_closed_without_both_switches(
        self, monkeypatch
    ):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", raising=False)
        with pytest.raises(IndeedAccessBlocked, match="submission is disabled"):
            assert_indeed_apply_authorized()

    def test_blocked_message_points_to_verification_record(self):
        doc = REPO_ROOT / indeed_mod.INDEED_INTEGRATION_DOC
        assert doc.exists(), f"missing evidence doc: {doc}"
        assert "Terms of Service" in indeed_mod.INDEED_BLOCKED_MESSAGE
        assert "written permission" in indeed_mod.INDEED_BLOCKED_MESSAGE


# ============================================================
# Unguarded apply-flow helpers (pure page reads; no entry point)
# ============================================================


class TestApplyFlowHelpers:
    def test_save_button_never_treated_as_apply(self):
        flow = IndeedApplyFlow(FakePage(), make_ctx())
        page = FakePage(
            elements={
                BUTTON_SELECTOR: [FakeElement(tag="button", text="Save job")]
            }
        )
        assert flow._find_apply_control(page) is None

    def test_submit_is_not_mistaken_for_progress(self):
        flow = IndeedApplyFlow(FakePage(), make_ctx())
        submit = FakeElement(tag="button", text="Submit Application")
        page = FakePage(elements={BUTTON_SELECTOR: [submit]})
        assert flow._final_submit_control(page) is submit
        assert flow._progress_control(page) is None

    def test_challenge_and_already_applied_states_detected(self):
        flow = IndeedApplyFlow(FakePage(), make_ctx())
        challenge = FakePage(
            elements={
                "body": [
                    FakeElement(
                        tag="body",
                        text="Verify you are human captcha robot check",
                    )
                ]
            },
            url="https://www.indeed.com/viewjob?jk=abc123",
        )
        assert flow._detect_state(challenge) == "challenge"
        applied = FakePage(
            elements={
                "body": [
                    FakeElement(tag="body", text="You already applied to this job")
                ]
            },
            url="https://www.indeed.com/viewjob?jk=abc123",
        )
        assert flow._detect_state(applied) == "already_applied"

    def test_unknown_required_field_reported_not_invented(self):
        required = FakeElement(
            tag="input",
            attrs={"placeholder": "preferred t-shirt size", "required": "true"},
            text="",
            value="",
        )
        page = FakePage(elements={FILL_SELECTOR: [required]})
        ctx = make_ctx(
            profile={"knowledge_path": "config/does-not-exist.json"}
        )
        flow = IndeedApplyFlow(page, ctx)
        filled, unresolved = flow._fill_visible_fields(page)
        assert filled == 0
        assert unresolved == ["preferred t-shirt size"]

def _choice_field(
    input_type: str,
    *,
    question: str,
    name: str = "",
    checked: bool = False,
    required: bool = True,
) -> FakeElement:
    """Create a choice control compatible with the existing fake DOM."""
    attrs = {
        "type": input_type,
        "aria-label": question,
    }
    if name:
        attrs["name"] = name
    if required:
        attrs["required"] = "true"

    field = FakeElement(tag="input", attrs=attrs)
    field.checked = checked

    # FakeElement.evaluate normally returns its tag. For this test,
    # emulate a missing fieldset/ARIA-group question so the production
    # code exercises its accessible-label fallback.
    field.evaluate = lambda expression, arg=None: (
        "" if "el => {" in str(expression) else field.tag
    )
    return field


def test_required_radio_group_reported_once_when_unanswered():
    question = "Are you authorized to work in this country?"
    choices = [
        _choice_field("radio", question=question, name="work_authorization"),
        _choice_field("radio", question=question, name="work_authorization"),
        _choice_field("radio", question=question, name="work_authorization"),
    ]
    page = FakePage(
        elements={
            "input[type='radio'], input[type='checkbox']": choices,
            FILL_SELECTOR: [],
        }
    )

    flow = IndeedApplyFlow(page, make_ctx())
    filled, unresolved = flow._fill_visible_fields(page)

    assert filled == 0
    assert len(unresolved) == 1
    assert "authorized to work" in unresolved[0]


def test_existing_required_radio_selection_is_preserved():
    question = "Are you authorized to work in this country?"
    choices = [
        _choice_field("radio", question=question, name="work_authorization"),
        _choice_field(
            "radio",
            question=question,
            name="work_authorization",
            checked=True,
        ),
        _choice_field("radio", question=question, name="work_authorization"),
    ]
    page = FakePage(
        elements={
            "input[type='radio'], input[type='checkbox']": choices,
            FILL_SELECTOR: [],
        }
    )

    flow = IndeedApplyFlow(page, make_ctx())
    filled, unresolved = flow._fill_visible_fields(page)

    assert filled == 0
    assert unresolved == []
    assert [choice.is_checked() for choice in choices] == [
        False, True, False
    ]


def test_unanswered_required_checkbox_is_reported():
    checkbox = _choice_field(
        "checkbox",
        question="I agree to the application terms",
    )
    page = FakePage(
        elements={
            "input[type='radio'], input[type='checkbox']": [checkbox],
            FILL_SELECTOR: [],
        }
    )

    flow = IndeedApplyFlow(page, make_ctx())
    filled, unresolved = flow._fill_visible_fields(page)

    assert filled == 0
    assert len(unresolved) == 1
    assert "application terms" in unresolved[0]
    assert checkbox.is_checked() is False


class TestRegression:
    def test_registry_and_search_url_intact(self):
        from apps.jobboards.boards.base import get_board

        assert get_board("indeed") is IndeedBoard
        board = IndeedBoard(make_ctx())
        url = board._build_search_url("data engineer", "SF", 2)
        assert url.startswith(indeed_mod.SEARCH_BASE)
        assert "start=10" in url
