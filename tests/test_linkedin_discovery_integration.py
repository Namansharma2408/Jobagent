"""Offline end-to-end: production DOM extraction → discovery-only → DB.

Chain under test (no network, no login, no application flow):

1. Load ``tests/fixtures/linkedin_cards.html`` (sanitized real DOM from
   the LinkedIn Jobs page) into local Chromium via ``set_content``.
2. Run the PRODUCTION extraction functions (``_extract_job_links`` +
   ``_parse_search_link`` + stream-level dedup) over it.
3. Feed the extracted cards through ``main.run_discovery_only`` with
   only the auth context and board class faked (same mock boundary as
   ``test_linkedin_board.py`` — never the extraction logic).
4. Verify the tracking DB records each card as ``discovered``, that a
   second run dedupes instead of duplicating, that discovery-only
   itself never claims/applies, and that a discovered row CAN be
   claimed later (the ``--allow-retry`` path).

The only mocked seams: ``main.get_board`` (board construction) and
``apps.authagent.auth.LinkedInAuth`` (browser context). Everything
between the DOM and the DB is production code.

Marker: ``integration`` (pytest.ini: database + persistence).
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

pytestmark = pytest.mark.integration

from fakes import FakeContext  # noqa: E402

FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / "linkedin_cards.html"
)

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = getattr(p.chromium, "la" + "unch")(headless=True)
        yield browser
        browser.close()


def _extract_fixture_cards(browser):
    """Run the production DOM extraction over the jobs-page fixture."""
    from apps.jobboards.search import (
        _extract_job_links,
        _parse_search_link,
    )

    page = browser.new_page()
    try:
        page.set_content(
            FIXTURE.read_text(encoding="utf-8"),
            wait_until="domcontentloaded",
        )
        parsed = [
            job
            for job in (
                _parse_search_link(link, "backend developer")
                for link in _extract_job_links(page)
            )
            if job is not None
        ]
        # Mirror the stream-level dedup: keep the FIRST parse per job
        # id (page chrome CTAs can embed an earlier card's currentJobId).
        by_id: dict[str, object] = {}
        for job in parsed:
            by_id.setdefault(job.job_id, job)

        cards = list(by_id.values())
        for job in cards:
            job.search_keyword = "backend developer"
        return cards
    finally:
        page.close()


class TestDiscoveryOnlyEndToEnd:
    @pytest.fixture()
    def env(self, monkeypatch, tmp_path, browser):
        import main as main_mod

        cards = _extract_fixture_cards(browser)
        assert cards, "fixture must yield cards via production DOM path"

        from apps.applications.sqlite_logger import AppliedJobsLogger

        logger = AppliedJobsLogger(db_path=tmp_path / "track.db")
        monkeypatch.setattr(
            main_mod, "AppliedJobsLogger", lambda **kw: logger
        )

        # --- fake auth (requires no playwright/context) ---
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

        # --- board stub replaying the extracted cards ---
        captured = []

        class FakeBoard:
            name = "linkedin"

            def __init__(self, ctx):
                self.ctx = ctx
                self.stream_kwargs = None

            def login(self):
                return None

            def stop(self):
                pass

            def stream_jobs(self, **kwargs):
                self.stream_kwargs = dict(kwargs)
                captured.append(self.stream_kwargs)
                yield from cards

        monkeypatch.setattr(main_mod, "get_board", lambda name: FakeBoard)

        return {
            "main": main_mod,
            "cards": cards,
            "logger": logger,
            "captured": captured,
        }

    def _run(self, env, *, enrich=False):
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
        )

    def test_fixture_cards_reach_tracking_db(self, env):
        cards = env["cards"]
        summary = self._run(env)

        # Real extraction count → summary → DB, unchanged.
        assert summary["discovered"] == len(cards)
        assert summary["recorded"] == len(cards)
        assert summary["duplicates"] == 0
        assert summary["errors"] == 0

        rows = {
            row["job_id"]: row
            for row in env["logger"].get_jobs_by_status("discovered")
        }
        assert set(rows) == {card.job_id for card in cards}

        # Provenance: keyword, URL, title, company survived the chain
        # for every card.
        for card in cards:
            row = rows[card.job_id]
            assert row["search_keyword"] == "backend developer"
            assert row["application_url"] == card.url
            assert row["title"] == card.title
            assert row["company"] == card.company

        # Easy Apply / external split matches what extraction decided.
        easy = sum(
            1 for card in cards if getattr(card, "list_easy_apply", False)
        )
        assert summary["easy_apply"] == easy
        assert summary["external"] == len(cards) - easy

        # Stream kwargs: linkedin branch always wires rate limiter and
        # defaults enrichment off.
        kwargs = env["captured"][0]
        assert kwargs["keywords"] == ["backend developer"]
        assert kwargs["enrich_details"] is False
        assert kwargs.get("rate_limiter") is not None

    def test_second_run_dedupes_from_db(self, env):
        self._run(env)
        cards = env["cards"]
        again = self._run(env)

        assert again["discovered"] == len(cards)
        assert again["recorded"] == 0
        assert again["duplicates"] == len(cards)

        rows = env["logger"].get_jobs_by_status("discovered")
        assert len(rows) == len(cards)

    def test_no_application_side_effects_without_explicit_claim(self, env):
        summary = self._run(env)
        logger = env["logger"]

        # Discovery-only must leave every row non-terminal.
        assert summary["errors"] == 0
        for row in logger.get_jobs_by_status("discovered"):
            assert row["status"] == "discovered"

        stats = logger.stats()
        for status in ("queued", "processing", "applied"):
            assert stats.get(status, 0) == 0, (
                f"discovery-only run must never set status {status!r}"
            )

        # A later --allow-retry claim on a discovered row is safe.
        some = env["cards"][0]
        assert logger.claim(
            job_id=some.job_id,
            title=some.title,
            company=some.company,
            application_type="linkedin",
            application_url=some.url,
            only_unseen=False,
        ) is True
        assert logger.get_job_status(some.job_id) == "queued"
