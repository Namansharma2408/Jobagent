"""Authorized-browser Indeed discovery: guards, parsing, enrichment, DB.

Scope of this file (offline, no network, no browser):

* the two independent authorization switches (discovery vs. submission),
* the pure session classifier (checkpoint / access denied / rate limit /
  login wall / usable),
* job-detail extraction and identity verification,
* the enrichment merge (observed fields only),
* the discovery-only persistence chain (dedup, sparse updates, no
  application side effects).

Live browser evidence lives in ``docs/indeed_browser_run_report.md``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import apps.jobboards.boards.indeed as indeed_mod  # noqa: E402
from apps.jobboards.boards.base import BoardContext  # noqa: E402
from apps.jobboards.boards.indeed import (  # noqa: E402
    IndeedAccessBlocked,
    IndeedBoard,
    classify_indeed_session,
    enrich_job_card,
    extract_indeed_job_detail,
)
from apps.jobboards.search import JobCard  # noqa: E402

from fakes import FakeContext, FakeElement, FakePage  # noqa: E402

FIXTURE = REPO / "indeed.html"


def make_ctx(context=None, profile=None, search_config=None):
    return BoardContext(
        context=context if context is not None else FakeContext(),
        profile=profile or {},
        search_config=search_config or {},
    )


def detail_page(
    *,
    url="https://www.indeed.com/viewjob?jk=abc123",
    description="Build and maintain backend services in Python.",
    title="Software Engineer",
    company="Acme Corp",
    location="Remote - India",
    salary="₹20,000 - ₹30,000 a month",
    body="",
    company_selector="div.companyName",
    location_selector="div.companyLocation",
):
    elements = {
        "body": [FakeElement(tag="body", text=body)],
    }
    if description:
        elements["#jobDescriptionText"] = [
            FakeElement(tag="div", text=description)
        ]
    if title:
        elements["h1.jobTitle"] = [FakeElement(tag="h1", text=title)]
    if company:
        elements[company_selector] = [
            FakeElement(tag="div", text=company)
        ]
    if location:
        elements[location_selector] = [
            FakeElement(tag="div", text=location)
        ]
    if salary:
        elements[".salaryText"] = [FakeElement(tag="span", text=salary)]
    return FakePage(elements=elements, url=url)


# ============================================================
# Authorization: two independent switches
# ============================================================


class TestAuthorizationBoundary:
    def test_discovery_is_blocked_by_default(self, monkeypatch):
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", raising=False)
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", raising=False)
        assert indeed_mod.indeed_authorized_browser_enabled() is False
        with pytest.raises(IndeedAccessBlocked):
            indeed_mod.assert_live_indeed_access_authorized()

    def test_discovery_guard_is_fail_closed_before_browser_touch(
        self, monkeypatch
    ):
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", raising=False)

        class ExplodingContext:
            def __getattr__(self, name):
                raise AssertionError(
                    f"browser context touched while disabled: {name}"
                )

        board = IndeedBoard(make_ctx(context=ExplodingContext()))
        with pytest.raises(IndeedAccessBlocked):
            board.login()
        with pytest.raises(IndeedAccessBlocked):
            list(board.stream_jobs(keywords=["x"], location="y"))

    def test_discovery_enabled_by_explicit_switch(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        assert indeed_mod.indeed_authorized_browser_enabled() is True
        indeed_mod.assert_live_indeed_access_authorized()

    def test_apply_stays_blocked_when_only_discovery_is_enabled(
        self, monkeypatch
    ):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", raising=False)
        assert indeed_mod.indeed_authorized_apply_enabled() is False
        with pytest.raises(IndeedAccessBlocked, match="submission is disabled"):
            indeed_mod.assert_indeed_apply_authorized()

    def test_apply_needs_both_switches(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", "1")
        indeed_mod.assert_indeed_apply_authorized()

    def test_apply_switch_alone_is_not_enough(self, monkeypatch):
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", raising=False)
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", "1")
        with pytest.raises(IndeedAccessBlocked):
            indeed_mod.assert_indeed_apply_authorized()

    def test_signed_out_session_is_reported_and_never_typed_into(self, monkeypatch):
        """A signed-out home page must not trigger credential entry."""
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = FakePage(
            elements={
                "body": [
                    FakeElement(
                        tag="body",
                        text=(
                            "Create an account or sign in to see your "
                            "personalised job recommendations."
                        ),
                    )
                ],
            },
            url="https://www.indeed.com/",
        )
        board = IndeedBoard(make_ctx(context=FakeContext(pages=[page])))
        # No email/password field exists in the fake page: the old
        # credential flow would have raised "Indeed login failed".
        board.login()  # must not raise

    def test_signed_out_session_does_not_block_discovery(self, monkeypatch):
        """Indeed serves public cards signed out: discovery continues."""
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = FakePage(
            elements={
                "body": [
                    FakeElement(
                        tag="body",
                        text="Create an account or sign in to see your "
                        "personalised job recommendations.",
                    )
                ],
            },
            url="https://www.indeed.com/",
        )
        board = IndeedBoard(make_ctx(context=FakeContext(pages=[page])))
        session = classify_indeed_session(page.url, "Create an account or sign in")
        assert session.is_usable
        assert board.login() is page

    def test_board_apply_to_job_is_guarded(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", raising=False)
        board = IndeedBoard(make_ctx())
        job = JobCard(
            job_id="abc123",
            title="Test Job",
            company="Acme",
            url="https://www.indeed.com/viewjob?jk=abc123",
        )
        with pytest.raises(IndeedAccessBlocked):
            board.apply_to_job(job)

    def test_apply_flow_run_is_guarded(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        monkeypatch.delenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", raising=False)
        flow = indeed_mod.IndeedApplyFlow(FakePage(), make_ctx())
        job = JobCard(
            job_id="abc123",
            title="Test Job",
            company="Acme",
            url="https://www.indeed.com/viewjob?jk=abc123",
        )
        with pytest.raises(IndeedAccessBlocked):
            flow.run(job)

    def test_ats_provider_stays_fail_closed(self):
        """The generic ATS provider must not gain network capability."""
        from apps.discovery.ats.indeed import IndeedProvider
        from apps.discovery.ats.types import ATSAuthorizationError

        provider = IndeedProvider()
        assert provider.capabilities == frozenset()
        with pytest.raises(ATSAuthorizationError):
            provider.discover_jobs("Acme", "")

    def test_module_never_automates_credential_entry(self):
        """The adapter must not type credentials into a login form."""
        source = Path(indeed_mod.__file__).read_text(encoding="utf-8")
        for token in (
            "resolve_credentials",
            "universal_login_fallback",
            "ifl-InputFormField-password",
        ):
            assert token not in source


# ============================================================
# Session classification (pure)
# ============================================================


class TestSessionClassification:
    def test_clean_page_is_usable(self):
        session = classify_indeed_session(
            "https://www.indeed.com/jobs?q=x", "Software Engineer Acme"
        )
        assert session.state == indeed_mod.SESSION_USABLE
        assert session.is_usable

    def test_the_footer_legal_notice_is_not_a_checkpoint(self):
        """Indeed names reCAPTCHA in its footer on EVERY page.

        Matching the bare word turned every rendered page into a
        checkpoint, which is why every Indeed run reported
        ``blocked=checkpoint``.
        """
        body = (
            "Skip to main content\n"
            "Home\n"
            "We didn't find any results for this search.\n"
            "This site is protected by reCAPTCHA and the Google Privacy "
            "Policy and Terms of Service apply.\n"
            "Privacy Center and ad choices\n"
        )
        session = classify_indeed_session(
            "https://www.indeed.com/jobs?q=x", body
        )
        assert session.state == indeed_mod.SESSION_USABLE

    def test_a_real_captcha_challenge_is_still_a_checkpoint(self):
        body = (
            "Select all images with traffic lights\n"
            "I'm not a robot\n"
            "This site is protected by reCAPTCHA and the Google Privacy "
            "Policy and Terms of Service apply.\n"
        )
        session = classify_indeed_session(
            "https://www.indeed.com/jobs?q=x", body
        )
        assert session.state == indeed_mod.SESSION_CHECKPOINT

    def test_a_cloudflare_interstitial_is_still_a_checkpoint(self):
        session = classify_indeed_session(
            "https://www.indeed.com/", "Just a moment..."
        )
        assert session.state == indeed_mod.SESSION_CHECKPOINT

    def test_checkpoint_is_detected(self):
        session = classify_indeed_session(
            "https://www.indeed.com/", "Verify you are human captcha"
        )
        assert session.state == indeed_mod.SESSION_CHECKPOINT
        assert session.is_checkpoint
        assert session.retryable is False

    def test_rate_limit_wins_over_checkpoint_and_is_retryable(self):
        session = classify_indeed_session(
            "https://www.indeed.com/",
            "Unusual traffic from your computer network",
        )
        assert session.state == indeed_mod.SESSION_RATE_LIMITED
        assert session.is_rate_limited
        assert session.retryable is True

    def test_access_denied_is_distinct_from_checkpoint(self):
        session = classify_indeed_session(
            "https://www.indeed.com/", "Access denied"
        )
        assert session.state == indeed_mod.SESSION_ACCESS_DENIED
        assert session.is_access_denied

    def test_login_wall_is_detected(self):
        session = classify_indeed_session(
            "https://www.indeed.com/jobs?q=x",
            "Please sign in to continue to see jobs",
        )
        assert session.state == indeed_mod.SESSION_LOGIN_REQUIRED
        assert session.requires_manual_login

    def test_plain_sign_in_link_is_not_a_login_wall(self):
        """Indeed serves public cards signed out: a sign-in link is not a wall."""
        session = classify_indeed_session(
            "https://www.indeed.com/jobs?q=x",
            "Sign in | Create an account | Software Engineer | Acme",
        )
        assert session.state == indeed_mod.SESSION_USABLE

    def test_code_guard_and_site_block_are_different_types(self):
        assert issubclass(indeed_mod.IndeedAccessBlocked, RuntimeError)
        assert issubclass(indeed_mod.IndeedSessionBlocked, RuntimeError)
        assert not issubclass(
            indeed_mod.IndeedSessionBlocked, indeed_mod.IndeedAccessBlocked
        )
    def test_rate_limit_wins_when_job_content_is_present(self):
        session = classify_indeed_session(
            "https://www.indeed.com/jobs?q=x",
            "Software Engineer | Acme\n"
            "Unusual traffic from your computer network",
            has_content=True,
        )
        assert session.state == indeed_mod.SESSION_RATE_LIMITED
        assert session.is_rate_limited
        assert session.retryable is True


# ============================================================
# Detail extraction + identity
# ============================================================


class TestDetailExtraction:
    def test_observed_fields_are_extracted(self):
        page = detail_page(
            body=(
                "Software Engineer\n30+ days ago\n"
                "12 applicants\nJob type\nFull-time"
            )
        )
        detail = extract_indeed_job_detail(
            page, expected_job_id="abc123", expected_title="Software Engineer"
        )
        assert detail["state"] == "usable"
        assert "backend services" in detail["job_description"]
        assert detail["company"] == "Acme Corp"
        assert detail["location"] == "Remote - India"
        assert "20,000" in detail["salary_text"]
        assert "30+ days ago" in detail["posted_text"]
        assert "12 applicants" in detail["applicants_text"]
        assert detail["employment_type"] == "Full-time"

    def test_missing_fields_stay_empty(self):
        page = detail_page(
            description="", company="", location="", salary="",
            body="Software Engineer",
        )
        detail = extract_indeed_job_detail(
            page, expected_job_id="abc123", expected_title="Software Engineer"
        )
        assert detail["job_description"] == ""
        assert detail["company"] == ""
        assert detail["location"] == ""
        assert detail["salary_text"] == ""
        assert detail["posted_text"] == ""

    def test_identity_mismatch_is_reported_and_nothing_is_extracted(self):
        page = detail_page(url="https://www.indeed.com/viewjob?jk=other999")
        detail = extract_indeed_job_detail(
            page, expected_job_id="abc123", expected_title="Software Engineer"
        )
        assert detail["state"] == "identity_mismatch"
        assert detail["job_description"] == ""

    def test_title_mismatch_without_id_is_reported(self):
        page = detail_page(
            url="https://www.indeed.com/viewjob", title="Marketing Lead"
        )
        detail = extract_indeed_job_detail(
            page, expected_job_id="", expected_title="Software Engineer"
        )
        assert detail["state"] == "identity_mismatch"

    def test_checkpoint_on_detail_page_is_classified(self):
        page = detail_page(body="Verify you are human")
        detail = extract_indeed_job_detail(
            page, expected_job_id="abc123", expected_title="Software Engineer"
        )
        assert detail["state"] == "checkpoint"

    def test_empty_page_is_not_reported_as_usable(self):
        page = detail_page(description="", title="", body="")
        detail = extract_indeed_job_detail(
            page, expected_job_id="abc123", expected_title="Software Engineer"
        )
        assert detail["state"] == "not_found"


# ============================================================
# Enrichment merge
# ============================================================


class TestEnrichmentMerge:
    def _job(self, **over):
        base = dict(
            job_id="abc123",
            title="Software Engineer",
            company="Acme Corp",
            url="https://www.indeed.com/viewjob?jk=abc123",
            location="Remote - India",
        )
        base.update(over)
        return JobCard(**base)

    def test_observed_detail_is_merged(self):
        page = detail_page(body="30+ days ago")
        job = enrich_job_card(page, self._job())
        assert job.enriched is True
        assert "backend services" in job.job_description
        assert job.posted_text == "30+ days ago"

    def test_list_data_is_never_overwritten_by_detail(self):
        page = detail_page(company="Other Corp", location="Berlin")
        job = enrich_job_card(page, self._job())
        assert job.company == "Acme Corp"
        assert job.location == "Remote - India"

    def test_missing_detail_keeps_the_card_un_enriched(self):
        page = detail_page(description="", body="")
        job = enrich_job_card(page, self._job())
        assert job.enriched is False
        assert job.job_description == ""

    def test_identity_mismatch_leaves_the_card_un_enriched(self):
        page = detail_page(url="https://www.indeed.com/viewjob?jk=abc123")
        # The site redirects to a different posting than the one opened.
        page.redirects["https://www.indeed.com/viewjob"] = (
            "https://www.indeed.com/viewjob?jk=other999",
            False,
        )
        job = enrich_job_card(page, self._job())
        assert job.enriched is False
        assert job.job_description == ""

    def test_navigation_failure_leaves_the_card_un_enriched(self):
        page = detail_page()
        page.fail_goto = True
        job = enrich_job_card(page, self._job())
        assert job.enriched is False
        assert job.job_description == ""


# ============================================================
# Listing parsing against the real fixture
# ============================================================


class TestListingParsing:
    def test_fixture_cards_map_to_job_cards(self):
        rows = indeed_mod.parse_search_html(
            FIXTURE.read_text(encoding="utf-8", errors="ignore"),
            keyword="software engineer",
        )
        assert rows, "the real Indeed fixture must yield cards"
        job = indeed_mod.card_dict_to_job(rows[0], keyword="software engineer")
        assert job is not None
        assert job.job_id
        assert job.url.startswith("https://www.indeed.com/viewjob?jk=")

    def test_identity_is_stable_across_reparsing(self):
        html = FIXTURE.read_text(encoding="utf-8", errors="ignore")
        first = [row["job_id"] for row in indeed_mod.parse_search_html(html)]
        second = [row["job_id"] for row in indeed_mod.parse_search_html(html)]
        assert first == second
        assert len(set(first)) == len(first)

    def test_canonical_url_strips_tracking_parameters(self):
        assert indeed_mod.normalize_job_url(
            "https://www.indeed.com/rc/clk?jk=abc123&bb=1", "abc123"
        ) == "https://www.indeed.com/viewjob?jk=abc123"

    def test_visitor_token_in_search_url_is_not_a_job_id(self):
        """``&vjk=`` is Indeed's visitor key, not a job id."""
        assert (
            indeed_mod.job_id_from_href(
                "https://www.indeed.com/jobs?q=x&vjk=03616222f7fd152f"
            )
            is None
        )


# ============================================================
# Eligibility (remote-only) — reused existing logic
# ============================================================


class TestEligibility:
    def test_unknown_location_is_not_treated_as_remote(self):
        from apps.jobboards.remote_filter import RemoteOnlyRejection

        with pytest.raises(RemoteOnlyRejection):
            indeed_mod.check_job_remote(
                title="Software Engineer",
                location="",
                source="indeed",
                enabled=True,
            )

    def test_explicit_remote_location_is_accepted(self):
        indeed_mod.check_job_remote(
            title="Software Engineer",
            location="Remote - India",
            source="indeed",
            enabled=True,
        )

    def test_onsite_location_is_rejected(self):
        from apps.jobboards.remote_filter import RemoteOnlyRejection

        with pytest.raises(RemoteOnlyRejection):
            indeed_mod.check_job_remote(
                title="Software Engineer",
                location="San Jose, CA",
                source="indeed",
                enabled=True,
            )


class TestStopSourceSemantics:
    """A restriction must stop the source, not be retried blindly."""

    def _board(self, page, monkeypatch):
        board = IndeedBoard(make_ctx(context=FakeContext(pages=[page])))
        monkeypatch.setattr(
            IndeedBoard, "_wait_for_results", lambda self, p, timeout_ms=12_000: False
        )
        # No real pause between searches in the offline suite.
        monkeypatch.setattr(IndeedBoard, "_pace", staticmethod(lambda d: None))
        return board

    def test_checkpoint_stops_the_source(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Just a moment...")],
            },
            url="https://www.indeed.com/jobs?q=x",
        )
        board = self._board(page, monkeypatch)
        with pytest.raises(indeed_mod.IndeedSessionBlocked) as excinfo:
            list(board.stream_jobs(keywords=["x"], location=""))
        assert excinfo.value.state == indeed_mod.SESSION_CHECKPOINT
        assert excinfo.value.retryable is False

    def test_rate_limit_stops_the_source(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = FakePage(
            elements={
                "body": [
                    FakeElement(
                        tag="body",
                        text="Unusual traffic from your computer network",
                    )
                ],
            },
            url="https://www.indeed.com/jobs?q=x",
        )
        board = self._board(page, monkeypatch)
        with pytest.raises(Exception) as excinfo:
            list(board.stream_jobs(keywords=["x"], location=""))
        assert "paused" in str(excinfo.value).lower()

    def test_closed_browser_stops_the_source(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = FakePage(url="https://www.indeed.com/jobs?q=x")
        page.goto = lambda *a, **kw: (_ for _ in ()).throw(
            RuntimeError("Target page, context or browser has been closed")
        )
        board = self._board(page, monkeypatch)
        with pytest.raises(indeed_mod.IndeedBrowserClosed):
            list(board.stream_jobs(keywords=["x"], location=""))

    def test_empty_result_set_does_not_stop_the_source(self, monkeypatch):
        """A genuinely empty SERP is a normal outcome, not a restriction."""
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Software Engineer")],
            },
            url="https://www.indeed.com/jobs?q=x",
        )
        board = self._board(page, monkeypatch)
        assert list(board.stream_jobs(keywords=["x"], location="")) == []


# ============================================================
# Source cooldown after a refusal
# ============================================================


class TestSourceCooldown:
    """A refusal must pause the source, not be retried immediately.

    Indeed answers a burst of requests with a challenge or a block page.
    That refusal is not an HTTP 429, so the shared rate limiter never
    backs off by itself and the next run repeats the refusal. The board
    therefore records a cooldown explicitly.
    """

    def _board(self, page, monkeypatch, search_config=None):
        board = IndeedBoard(
            make_ctx(context=FakeContext(pages=[page]), search_config=search_config)
        )
        monkeypatch.setattr(
            IndeedBoard,
            "_wait_for_results",
            lambda self, p, timeout_ms=12_000: False,
        )
        monkeypatch.setattr(IndeedBoard, "_pace", staticmethod(lambda d: None))
        return board

    def _checkpoint_page(self):
        return FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Just a moment...")],
            },
            url="https://www.indeed.com/jobs?q=x",
        )

    def test_checkpoint_pauses_the_source(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")

        class RecordingLimiter:
            def __init__(self):
                self.paused = []

            def before_request(self):
                return None

            def pause_source(self, seconds):
                self.paused.append(seconds)
                return 0.0

        limiter = RecordingLimiter()
        board = self._board(self._checkpoint_page(), monkeypatch)
        with pytest.raises(indeed_mod.IndeedSessionBlocked):
            list(
                board.stream_jobs(
                    keywords=["x"], location="", rate_limiter=limiter
                )
            )
        assert limiter.paused == [IndeedBoard.CHALLENGE_COOLDOWN_SECONDS]

    def test_the_cooldown_persists_for_the_next_run(self, monkeypatch, tmp_path):
        """The pause must survive the process, so the next run waits."""
        from apps.jobboards.rate_limit import SourceRateLimiter, SourceRateLimited

        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        db_path = tmp_path / "jobs.sqlite3"
        limiter = SourceRateLimiter("indeed", db_path)

        board = self._board(self._checkpoint_page(), monkeypatch)
        with pytest.raises(indeed_mod.IndeedSessionBlocked):
            list(
                board.stream_jobs(
                    keywords=["x"], location="", rate_limiter=limiter
                )
            )

        next_run = SourceRateLimiter("indeed", db_path)
        with pytest.raises(SourceRateLimited):
            next_run.ensure_available()

    def test_no_limiter_does_not_break_the_run(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        board = self._board(self._checkpoint_page(), monkeypatch)
        with pytest.raises(indeed_mod.IndeedSessionBlocked):
            list(board.stream_jobs(keywords=["x"], location=""))

    def test_the_operator_may_clear_the_challenge_by_hand(self, monkeypatch):
        """On the attached route the agent waits for the operator."""
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        page = self._checkpoint_page()
        board = self._board(page, monkeypatch)
        board.ctx.operator_attached = True

        waited = []

        def _fake_wait(self_, target_page):
            waited.append(target_page)
            return True

        monkeypatch.setattr(IndeedBoard, "_wait_for_operator", _fake_wait)

        with pytest.raises(indeed_mod.IndeedSessionBlocked):
            list(board.stream_jobs(keywords=["x"], location=""))
        # The agent asked the operator, and stopped once the challenge
        # was still showing.
        assert waited == [page]

    def test_the_operator_is_not_asked_without_the_attached_route(
        self, monkeypatch
    ):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        board = self._board(self._checkpoint_page(), monkeypatch)

        called = []
        monkeypatch.setattr(
            IndeedBoard,
            "_wait_for_operator",
            lambda self, page: called.append(page) or True,
        )

        with pytest.raises(indeed_mod.IndeedSessionBlocked):
            list(board.stream_jobs(keywords=["x"], location=""))
        assert called == []

    def test_per_board_pacing_override_wins(self, monkeypatch):
        """``search_config["indeed"]`` may slow the board down."""
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        seen = []

        def _fake_pace(delay_range):
            seen.append(list(delay_range))

        page = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Software Engineer")],
            },
            url="https://www.indeed.com/jobs?q=x",
        )
        board = self._board(
            page,
            monkeypatch,
            search_config={
                "inter_job_delay_s": [2.0, 5.0],
                "indeed": {"inter_job_delay_s": [20.0, 40.0]},
            },
        )
        monkeypatch.setattr(IndeedBoard, "_pace", staticmethod(_fake_pace))
        list(
            board.stream_jobs(
                keywords=["x"],
                location="",
                max_pages_per_keyword=2,
            )
        )
        assert seen == [[20.0, 40.0]]

    def test_shared_pacing_is_used_without_an_override(self, monkeypatch):
        monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
        seen = []

        page = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Software Engineer")],
            },
            url="https://www.indeed.com/jobs?q=x",
        )
        board = self._board(
            page,
            monkeypatch,
            search_config={"inter_job_delay_s": [2.0, 5.0]},
        )
        monkeypatch.setattr(
            IndeedBoard,
            "_pace",
            staticmethod(lambda d: seen.append(list(d))),
        )
        list(
            board.stream_jobs(
                keywords=["x"],
                location="",
                max_pages_per_keyword=2,
            )
        )
        assert seen == [[2.0, 5.0]]


# ============================================================
# Browser profile configuration helpers
# ============================================================


class TestBrowserProfileStatus:
    def _settings(self, tmp_path, **over):
        import dataclasses

        from apps.core.config import settings

        base = dataclasses.replace(
            settings,
            browser_user_data_dir="",
            browser_profile_directory="",
            browser_executable_path="",
            browser_channel="",
        )
        return dataclasses.replace(base, **over)

    def test_missing_profile_is_reported_as_blocker(self, tmp_path, monkeypatch):
        from apps.browser import manager

        monkeypatch.setattr(
            manager,
            "settings",
            self._settings(
                tmp_path,
                browser_user_data_dir=str(tmp_path / "missing"),
                browser_profile_directory="Profile 1",
            ),
        )
        status = manager.browser_profile_status()
        assert status.configured is True
        assert status.exists is False
        assert "does not exist" in status.blocker
        assert status.launchable is False

    def test_valid_profile_is_launchable(self, tmp_path, monkeypatch):
        from apps.browser import manager

        root = tmp_path / "chrome"
        (root / "Profile 1").mkdir(parents=True)
        monkeypatch.setattr(
            manager,
            "settings",
            self._settings(
                tmp_path,
                browser_user_data_dir=str(root),
                browser_profile_directory="Profile 1",
                browser_executable_path="/usr/bin/google-chrome-stable",
                browser_channel="chrome",
            ),
        )
        status = manager.browser_profile_status()
        assert status.exists is True
        assert status.profile_directory_exists is True
        assert status.blocker == ""
        assert status.launchable is True
        assert status.profile_path == str(root / "Profile 1")

    def test_in_use_profile_is_reported(self, tmp_path, monkeypatch):
        import os
        import socket

        from apps.browser import manager

        root = tmp_path / "chrome"
        (root / "Profile 1").mkdir(parents=True)
        lock = root / "SingletonLock"
        lock.symlink_to(f"{socket.gethostname()}-{os.getpid()}")
        monkeypatch.setattr(
            manager,
            "settings",
            self._settings(
                tmp_path,
                browser_user_data_dir=str(root),
                browser_profile_directory="Profile 1",
            ),
        )
        status = manager.browser_profile_status()
        assert status.in_use is True
        assert "in use" in status.blocker

    def test_status_never_exposes_secrets(self):
        from apps.browser import manager

        fields = set(manager.BrowserProfileStatus.__dataclass_fields__)
        for forbidden in ("cookie", "token", "password", "secret"):
            assert not any(forbidden in field for field in fields)
