"""Indeed discovery-only persistence chain (offline, real DB, no browser).

Chain under test:

1. Parse the REAL ``indeed.html`` SERP fixture with the production
   parser (``parse_search_html`` → ``card_dict_to_job``).
2. Feed the cards through ``main.run_discovery_only`` with only the
   auth context and the board class faked — everything between the
   parsed listing and the tracking database is production code.
3. Verify: rows are recorded as ``discovered`` and attributed to
   Indeed, a second run dedupes instead of duplicating, an enriched
   description is persisted, a later thinner observation never erases
   stored data, and discovery-only never claims or applies.

Marker: ``integration`` (pytest.ini: database + persistence).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

pytestmark = pytest.mark.integration

from fakes import FakeContext  # noqa: E402

FIXTURE = REPO / "indeed.html"


def _cards(keyword="software engineer", limit=3):
    from apps.jobboards.boards.indeed import (
        card_dict_to_job,
        parse_search_html,
    )

    rows = parse_search_html(
        FIXTURE.read_text(encoding="utf-8", errors="ignore"),
        keyword=keyword,
    )
    cards = []
    for row in rows:
        card = card_dict_to_job(row, keyword=keyword)
        if card is not None:
            cards.append(card)
    return cards[:limit]


@pytest.fixture()
def env(monkeypatch, tmp_path):
    import main as main_mod

    from apps.applications.sqlite_logger import AppliedJobsLogger

    logger = AppliedJobsLogger(db_path=tmp_path / "track.db")
    monkeypatch.setattr(main_mod, "AppliedJobsLogger", lambda **kw: logger)

    class FakeAuth:
        def __init__(self, *a, **kw):
            self.context = None

        def start(self):
            self.context = FakeContext()
            return self.context

        def stop(self):
            self.context = None

    monkeypatch.setattr("apps.authagent.auth.LinkedInAuth", FakeAuth)

    state = {"cards": [], "kwargs": [], "board": None}

    class FakeBoard:
        name = "indeed"

        def __init__(self, ctx):
            self.ctx = ctx

        def login(self):
            return None

        def stop(self):
            pass

        def stream_jobs(self, **kwargs):
            state["kwargs"].append(dict(kwargs))
            for card in state["cards"]:
                yield card

    monkeypatch.setattr(main_mod, "get_board", lambda name: FakeBoard)

    state["logger"] = logger
    state["main"] = main_mod
    return state


def _run(env, *, enrich=False, cards=None):
    if cards is not None:
        env["cards"] = cards
    return env["main"].run_discovery_only(
        board_name="indeed",
        search_config={
            "keywords": ["software engineer"],
            "location": "India",
            "locations": ["India"],
            "remote_only": False,
        },
        profile={},
        headless=True,
        enrich_details=enrich,
    )


class TestIndeedDiscoveryOnlyPersistence:
    def test_fixture_cards_reach_the_tracking_db(self, env):
        cards = _cards()
        assert cards, "the real Indeed fixture must yield cards"
        summary = _run(env, cards=cards)

        assert summary["discovered"] == len(cards)
        assert summary["recorded"] == len(cards)
        assert summary["duplicates"] == 0
        assert summary["errors"] == 0

        rows = {
            row["job_id"]: row
            for row in env["logger"].get_jobs_by_status("discovered")
        }
        assert set(rows) == {card.job_id for card in cards}
        for card in cards:
            row = rows[card.job_id]
            assert row["application_type"] == "indeed"
            assert row["title"] == card.title
            assert row["company"] == card.company
            assert row["application_url"] == card.url
            assert row["search_keyword"] == "software engineer"

    def test_canonical_url_and_identity_are_stable(self, env):
        cards = _cards()
        _run(env, cards=cards)
        rows = env["logger"].get_jobs_by_status("discovered")
        for row in rows:
            assert row["canonical_url"].startswith(
                "https://www.indeed.com/viewjob"
            )
            assert row["identity_fingerprint"]

    def test_second_run_is_idempotent(self, env):
        cards = _cards()
        _run(env, cards=cards)
        again = _run(env)

        assert again["recorded"] == 0
        assert again["duplicates"] == len(cards)
        assert len(env["logger"].get_jobs_by_status("discovered")) == len(cards)

    def test_enriched_description_is_persisted(self, env):
        cards = _cards(limit=1)
        enriched = []
        for card in cards:
            card.job_description = "Observed description body."
            card.enriched = True
            enriched.append(card)
        summary = _run(env, enrich=True, cards=enriched)
        assert summary["enriched"] == 1

        rows = env["logger"].get_jobs_by_status("discovered")
        assert rows[0]["job_description"] == "Observed description body."

    def test_thin_observation_never_erases_stored_data(self, env):
        """A later card without a company must not blank the stored one."""
        cards = _cards(limit=1)
        rich = cards[0]
        rich.company = "Acme Corp"
        rich.job_description = "Observed description body."
        rich.enriched = True
        _run(env, enrich=True, cards=[rich])

        thin = cards[0]
        thin.company = ""
        thin.job_description = ""
        thin.enriched = False
        _run(env, cards=[thin])

        rows = env["logger"].get_jobs_by_status("discovered")
        assert len(rows) == 1
        assert rows[0]["company"] == "Acme Corp"
        assert rows[0]["job_description"] == "Observed description body."

    def test_duplicate_run_fills_only_missing_detail(self, env):
        cards = _cards(limit=1)
        thin = cards[0]
        thin.company = ""
        thin.job_description = ""
        _run(env, cards=[thin])

        richer = cards[0]
        richer.company = "Acme Corp"
        richer.job_description = "Observed description body."
        richer.enriched = True
        summary = _run(env, enrich=True, cards=[richer])

        assert summary["duplicates"] == 1
        rows = env["logger"].get_jobs_by_status("discovered")
        assert rows[0]["company"] == "Acme Corp"
        assert rows[0]["job_description"] == "Observed description body."

    def test_discovery_only_never_claims_or_applies(self, env):
        summary = _run(env, cards=_cards())
        stats = env["logger"].stats()
        for status in ("queued", "processing", "applied", "ready_to_submit"):
            assert stats.get(status, 0) == 0, (
                f"discovery-only must never set status {status!r}"
            )
        assert summary["errors"] == 0

    def test_persistence_failure_is_visible(self, env, monkeypatch):
        class Boom:
            def __init__(self, *a, **kw):
                self.sqlite_logger = env["logger"].sqlite_logger
                self.db_path = env["logger"].sqlite_logger.db_path

            def ever_seen(self, job_id):
                return False

            def record(self, **kwargs):
                raise RuntimeError("disk on fire")

            def update_observed_fields(self, **kwargs):
                return False

        monkeypatch.setattr(
            env["main"], "AppliedJobsLogger", lambda **kw: Boom()
        )
        summary = _run(env, cards=_cards(limit=1))
        assert summary["recorded"] == 0
        assert summary["errors"] == 1
