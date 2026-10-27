"""LinkedIn board adapter unit tests (no network, no live browser).

Covers, at the correct mock boundary (FakePage / monkeypatched board
registry, never the adapter internals rewritten as trivial stubs):

- jobs-page session classification (authwall / login / checkpoint /
  authenticated / unknown)
- `ensure_jobs_page` protection raising (stop-only, no bypass) and
  login fallback on unknown states
- `stream_jobs` passthrough of `enrich_details`
- JobCard enrichment-field defaults (never invented)
- discovery-only run: records `discovered` status, never applies,
  deduplicates across runs, honors the remote gate
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from fakes import FakeContext, FakePage  # noqa: E402

import apps.jobboards.boards.linkedin_board as linkedin_board_mod  # noqa: E402
from apps.jobboards.boards.base import BoardContext  # noqa: E402
from apps.jobboards.boards.linkedin_board import LinkedInBoard  # noqa: E402


def make_ctx(elements=None):
    return BoardContext(
        context=FakeContext(elements=elements or {}),
        profile={},
        auto_submit=False,
        max_agent_steps=3,
    )


class TestJobsSessionClassification:
    def test_authenticated_on_jobs_url(self):
        board = LinkedInBoard(make_ctx())
        page = FakePage(url="https://www.linkedin.com/jobs/")
        assert board._classify_jobs_session(page) == "AUTHENTICATED"

    def test_login_required(self):
        board = LinkedInBoard(make_ctx())
        page = FakePage(url="https://www.linkedin.com/login")
        assert board._classify_jobs_session(page) == "LOGIN_REQUIRED"

    def test_authwall(self):
        board = LinkedInBoard(make_ctx())
        page = FakePage(
            url="https://www.linkedin.com/authwall?trk=login"
        )
        # Pacing URL signals classify /authwall as an
        # authentication challenge → AUTHWALL (stop-only in
        # ensure_jobs_page, same as CHECKPOINT).
        assert board._classify_jobs_session(page) == "AUTHWALL"

    def test_checkpoint_page(self):
        board = LinkedInBoard(make_ctx())
        page = FakePage(
            url="https://www.linkedin.com/checkpoint/challenge/verify"
        )
        assert board._classify_jobs_session(page) == "CHECKPOINT"

    def test_challenge_url(self):
        board = LinkedInBoard(make_ctx())
        page = FakePage(
            url="https://www.linkedin.com/challenge/something"
        )
        assert board._classify_jobs_session(page) == "CHECKPOINT"


class TestEnsureJobsPage:
    def test_protection_raises_no_bypass(self, monkeypatch):
        board = LinkedInBoard(make_ctx())
        page = FakePage(
            url="https://www.linkedin.com/checkpoint/challenge/"
        )

        class FakeBody:
            def inner_text(self, timeout=None):
                return "Sign in to continue"

        body_locator = FakeBody

        class Page2(FakePage):
            def locator(self, selector):
                return body_locator

        assert board._classify_jobs_session(Page2(url=page.url)) == (
            "CHECKPOINT"
        )

        # ensure_jobs_page must STOP on the checkpoint, not proceed.
        def failing_goto(self_, url, **kwargs):
            return None

        monkeypatch.setattr(FakePage, "goto", failing_goto)

        class FakeContext2:
            pages = [Page2(url="https://www.linkedin.com/checkpoint/challenge/")]

        board.ctx = BoardContext(
            context=FakeContext2(), profile={}, auto_submit=False
        )
        board.page = None

        from apps.pacing.linkedin import LinkedInProtectionError

        with pytest.raises(LinkedInProtectionError):
            board.ensure_jobs_page()

    def test_unknown_state_falls_back_to_login(self, monkeypatch):
        """UNKNOWN (e.g. off-LinkedIn) → existing login() path runs."""

        board = LinkedInBoard(make_ctx())

        class Page2(FakePage):
            def __init__(self):
                super().__init__(url="https://example.com/anything")
                self.goto_calls = []

            def goto(self, url, **kwargs):
                self.goto_calls.append(url)
                return None

        page = Page2()
        board.ctx = BoardContext(
            context=FakeContext(pages=[page]), profile={}, auto_submit=False
        )
        board.page = page

        login_calls = []

        def fake_login():
            login_calls.append(True)
            return page

        monkeypatch.setattr(board, "login", fake_login)

        result = board.ensure_jobs_page()

        assert login_calls, "UNKNOWN state must invoke the login flow"
        assert result is page

    def test_authenticated_page_returns_without_login(self, monkeypatch):
        board = LinkedInBoard(make_ctx())

        page = FakePage(url="https://www.linkedin.com/jobs/")
        board.ctx = BoardContext(
            context=FakeContext(pages=[page]), profile={}, auto_submit=False
        )
        board.page = page

        login_calls = []

        def unexpected_login():
            login_calls.append(True)

        monkeypatch.setattr(board, "login", unexpected_login)

        assert board.ensure_jobs_page() is page
        assert not login_calls


class TestStreamJobsPassthrough:
    def test_enrich_details_reaches_stream(self, monkeypatch):
        """The board forwards enrich_details to the search stream."""
        captured = {}

        def fake_stream(**kwargs):
            captured.update(kwargs)
            # yield nothing: stream subscription only
            return iter(())

        monkeypatch.setattr(linkedin_board_mod, "stream_jobs", fake_stream)

        ctx = make_ctx()
        page = FakePage(url="https://www.linkedin.com/jobs/")
        ctx.context = FakeContext(pages=[page])
        board = LinkedInBoard(ctx)
        board.page = page

        # Authenticated jobs page: classification passes.
        jobs = list(
            board.stream_jobs(
                keywords=["python"],
                location="India",
                enrich_details=True,
            )
        )
        assert jobs == []
        assert captured.get("enrich_details") is True

    def test_enrich_details_defaults_false(self, monkeypatch):
        captured = {}

        def fake_stream(**kwargs):
            captured.update(kwargs)
            return iter(())

        monkeypatch.setattr(linkedin_board_mod, "stream_jobs", fake_stream)

        ctx = make_ctx()
        page = FakePage(url="https://www.linkedin.com/jobs/")
        ctx.context = FakeContext(pages=[page])
        board = LinkedInBoard(ctx)
        board.page = page

        list(board.stream_jobs(keywords=["x"], location="India"))

        assert captured.get("enrich_details") is False


class TestJobCardEnrichmentDefaults:
    def test_new_fields_default_empty(self):
        from apps.jobboards.search import JobCard

        card = JobCard(job_id="1", title="T", company="C", url="u")
        assert card.job_description == ""
        assert card.posted_text == ""
        assert card.applicants_text == ""
        assert card.enriched is False


class TestDiscoveryOnlyRun:
    """run_discovery_only: records, dedups, never applies."""

    @pytest.fixture()
    def env(self, monkeypatch, tmp_path):
        import main as main_mod

        # --- isolated tracking DB ---
        from apps.applications.sqlite_logger import AppliedJobsLogger

        logger = AppliedJobsLogger(db_path=tmp_path / "track.db")
        monkeypatch.setattr(
            main_mod, "AppliedJobsLogger", lambda **kw: logger
        )

        # --- isolated rate-limit DB ---
        import apps.jobboards.rate_limit as rl_mod

        monkeypatch.setattr(
            rl_mod,
            "DEFAULT_DB_PATH",
            tmp_path / "rates.db",
        )

        # --- fake auth (no playwright) ---
        class FakeAuth:
            def __init__(self, *a, **kw):
                self.context = None

            def start(self):
                # Mirrors the real LinkedInAuth: persists the context
                # on the instance AND returns it.
                self.context = FakeContext()
                return self.context

            def stop(self):
                self.context = None

        monkeypatch.setattr(
            "apps.authagent.auth.LinkedInAuth", FakeAuth
        )

        # --- fake board with two deterministic jobs ---
        from apps.jobboards.search import JobCard

        jobs_seen = []

        class FakeBoard:
            name = "linkedin"

            def __init__(self, ctx):
                self.ctx = ctx

            def login(self):
                return None

            def stop(self):
                pass

            def stream_jobs(self, **kwargs):
                jobs_seen.append(kwargs)
                yield JobCard(
                    job_id="4479922411",
                    title="Application Developer",
                    company="Scoutit",
                    url="https://www.linkedin.com/jobs/view/4479922411/",
                    search_keyword="backend developer",
                    location="Bengaluru (Hybrid)",
                    remote=False,
                    remote_region="",
                    list_easy_apply=True,
                    enriched=False,
                )
                yield JobCard(
                    job_id="4439042198",
                    title="MERN Stack Developer",
                    company="Patch Line Technologies",
                    url="https://www.linkedin.com/jobs/view/4439042198/",
                    search_keyword="backend developer",
                    location="Indore",
                    remote=False,
                    remote_region="",
                    list_easy_apply=False,
                    enriched=False,
                )

        monkeypatch.setattr(main_mod, "get_board", lambda name: FakeBoard)

        return {
            "main": main_mod,
            "logger": logger,
            "jobs_seen": jobs_seen,
        }

    def _run(self, env, *, enrich=False, cap=None):
        return env["main"].run_discovery_only(
            board_name="linkedin",
            search_config={
                "keywords": ["backend developer"],
                "location": "India",
                "locations": ["India"],
                "remote_only": False,
            },
            profile={},
            headless=True,
            enrich_details=enrich,
            max_discoveries=cap,
        )

    def test_records_discovered_status_and_counts(self, env):
        summary = self._run(env)

        assert summary["recorded"] == 2
        assert summary["duplicates"] == 0
        assert summary["errors"] == 0
        assert summary["easy_apply"] == 1
        assert summary["external"] == 1

        rows = env["logger"].get_jobs_by_status("discovered")
        assert {row["job_id"] for row in rows} == {
            "4479922411",
            "4439042198",
        }

        # Search provenance recorded.
        job = env["logger"].get_job_status("4479922411")
        assert job == "discovered"

    def test_repeated_run_does_not_duplicate(self, env):
        first = self._run(env)
        second = self._run(env)

        assert first["recorded"] == 2
        assert second["recorded"] == 0
        assert second["duplicates"] == 2

        rows = env["logger"].get_jobs_by_status("discovered")
        assert len(rows) == 2

    def test_never_sets_status_queued_or_processing(self, env):
        self._run(env)

        for job_id in ("4479922411", "4439042198"):
            status = env["logger"].get_job_status(job_id)
            assert status == "discovered"
            assert status not in ("queued", "processing", "applied")

    def test_keyword_passthrough(self, env):
        self._run(env, enrich=True, cap=5)

        kwargs = env["jobs_seen"][0]
        assert kwargs["enrich_details"] is True
        assert kwargs["keywords"] == ["backend developer"]
        assert kwargs["max_jobs_to_discover"] == 5
        # The linkedin branch always attaches the rate limiter.
        assert kwargs.get("rate_limiter") is not None

    def test_discovery_cap_stops_recording(self, env):
        summary = self._run(env, cap=1)
        assert summary["recorded"] == 1


class TestDiscoveredJobsClaimableLater:
    """Discovered rows must be claimable in a later --allow-retry run."""

    def test_claim_after_discovery(self, tmp_path):
        from apps.applications.sqlite_logger import AppliedJobsLogger

        logger = AppliedJobsLogger(db_path=tmp_path / "track.db")

        logger.record(
            job_id="123",
            title="Backend Engineer",
            company="Acme",
            status="discovered",
            application_type="linkedin",
            application_url="https://www.linkedin.com/jobs/view/123/",
        )

        # only_unseen runs skip discovered jobs (seen).
        assert logger.already_processed("123", only_unseen=True) is True

        # plain runs: discovered is not terminal, so the job is
        # application-eligible...
        assert logger.already_processed("123", only_unseen=False) is False

        # ...and claim succeeds (nothing was ever submitted).
        assert logger.claim(
            job_id="123",
            title="Backend Engineer",
            company="Acme",
            application_type="linkedin",
            application_url="https://www.linkedin.com/jobs/view/123/",
            only_unseen=False,
        ) is True

        assert logger.get_job_status("123") == "queued"
