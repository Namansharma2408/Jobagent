"""Exactly reconcilable card accounting for the Indeed board.

Before the outcome counters existed, two of the board's card outcomes
were silent (the within-search duplicate skip and the ``min_salary``
skip), so a live run could report "48 cards parsed" without being able
to explain where the other cards went.

These tests pin the two identities that make a run reconcilable:

* every parsed card ends in exactly one outcome
  (duplicate / remote-rejected / below-salary / accepted), and
* accepted cards split into yielded + dropped-by-budget, with yielded
  splitting into discovered + dropped-by-cap.

Offline only: the fake Playwright harness, no network.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from apps.jobboards.boards.base import BoardContext  # noqa: E402
from apps.jobboards.boards.indeed import IndeedBoard  # noqa: E402

from fakes import FakeContext, FakeElement, FakePage  # noqa: E402


def _card(job_id: str, title: str, location: str = "Remote - India",
          salary: str = "") -> FakeElement:
    children = {
        "a.jcs-JobTitle": [
            FakeElement(
                tag="a",
                attrs={
                    "href": f"https://www.indeed.com/viewjob?jk={job_id}",
                    "data-jk": job_id,
                },
                text=title,
            )
        ],
        "div[data-testid='text-location']": [
            FakeElement(tag="div", text=location)
        ],
    }
    if salary:
        children["[data-testid='attribute_snippet_testid salary-snippet-container']"] = [
            FakeElement(tag="div", text=salary)
        ]
    return FakeElement(tag="div", children=children)


def _page(cards: list[FakeElement], url: str = "https://www.indeed.com/jobs?q=x"):
    return FakePage(
        elements={
            "div.job_seen_beacon": cards,
            "body": [FakeElement(tag="body", text="results")],
        },
        url=url,
    )


def _board(page, monkeypatch, *, search_config=None):
    monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "1")
    board = IndeedBoard(
        BoardContext(
            context=FakeContext(pages=[page]),
            profile={},
            search_config=search_config or {},
        )
    )
    monkeypatch.setattr(
        IndeedBoard, "_wait_for_results", lambda self, p, timeout_ms=12_000: True
    )
    monkeypatch.setattr(IndeedBoard, "_pace", staticmethod(lambda d: None))
    return board


# ---------------------------------------------------------------------
# Board-level accounting
# ---------------------------------------------------------------------


def test_every_parsed_card_ends_in_exactly_one_outcome(monkeypatch):
    """duplicate + remote-rejected + below-salary + accepted == parsed."""
    cards = [
        _card("aaa111", "Remote Engineer"),                 # accepted
        _card("bbb222", "Remote Engineer 2"),               # accepted
        _card("ccc333", "Onsite Engineer", "San Jose, CA"),  # remote-rejected
        _card("ddd444", "Low Pay Engineer", salary="₹1,000 a month"),  # salary
        _card("aaa111", "Remote Engineer"),                 # duplicate in search
    ]
    board = _board(_page(cards), monkeypatch)
    jobs = list(
        board.stream_jobs(
            keywords=["x"],
            location="",
            min_salary=600000,
            remote_only=True,
            max_pages_per_keyword=1,
        )
    )

    counters = board.outcome_counters()
    assert counters["cards_seen"] == 5
    assert counters["cards_parsed"] == 5
    assert counters["cards_unparsed"] == 0
    assert counters["cards_duplicate_in_search"] == 1
    assert counters["cards_rejected_remote"] == 1
    assert counters["cards_below_min_salary"] == 1
    assert counters["cards_accepted"] == 2
    assert len(jobs) == 2

    assert counters["cards_parsed"] == (
        counters["cards_duplicate_in_search"]
        + counters["cards_rejected_remote"]
        + counters["cards_below_min_salary"]
        + counters["cards_accepted"]
    )


def test_remote_rejections_are_counted(monkeypatch):
    cards = [
        _card("aaa111", "Onsite Engineer", "San Jose, CA"),
        _card("bbb222", "Remote Engineer", "Remote - India"),
    ]
    board = _board(_page(cards), monkeypatch)
    list(
        board.stream_jobs(
            keywords=["x"], location="", remote_only=True,
            max_pages_per_keyword=1,
        )
    )

    counters = board.outcome_counters()
    assert counters["cards_rejected_remote"] == 1
    assert board.rejected_count == 1
    assert counters["cards_accepted"] == 1


def test_unparseable_cards_are_counted_not_lost(monkeypatch):
    """A card without a usable id/title is counted, not silently dropped."""
    broken = FakeElement(
        tag="div",
        children={
            "a.jcs-JobTitle": [
                FakeElement(tag="a", attrs={"href": ""}, text="")
            ]
        },
    )
    good = _card("aaa111", "Remote Engineer")
    board = _board(_page([broken, good]), monkeypatch)
    list(
        board.stream_jobs(
            keywords=["x"], location="", remote_only=False,
            max_pages_per_keyword=1,
        )
    )

    counters = board.outcome_counters()
    assert counters["cards_seen"] == 2
    assert counters["cards_parsed"] == 1
    assert counters["cards_unparsed"] == 1
    assert counters["cards_seen"] == (
        counters["cards_parsed"] + counters["cards_unparsed"]
    )


def test_budget_drops_are_counted(monkeypatch):
    """Cards accepted but discarded by the budget are counted."""
    cards = [
        _card("aaa111", "Remote Engineer"),
        _card("bbb222", "Remote Engineer 2"),
        _card("ccc333", "Remote Engineer 3"),
    ]
    board = _board(_page(cards), monkeypatch)
    jobs = list(
        board.stream_jobs(
            keywords=["x"], location="", remote_only=False,
            max_pages_per_keyword=1,
            max_jobs_to_discover=2,
        )
    )

    counters = board.outcome_counters()
    assert len(jobs) == 2
    assert counters["cards_accepted"] == 3
    assert counters["jobs_yielded"] == 2
    assert counters["jobs_dropped_budget"] == 1
    assert counters["cards_accepted"] == (
        counters["jobs_yielded"] + counters["jobs_dropped_budget"]
    )


def test_pages_rendered_and_empty_are_counted(monkeypatch):
    board = _board(_page([_card("aaa111", "Remote Engineer")]), monkeypatch)
    list(
        board.stream_jobs(
            keywords=["x"], location="", remote_only=False,
            max_pages_per_keyword=1,
        )
    )
    counters = board.outcome_counters()
    assert counters["pages_rendered"] == 1
    assert counters["pages_empty"] == 0


# ---------------------------------------------------------------------
# Run-level accounting (main.py)
# ---------------------------------------------------------------------


def test_reconciliation_helper_balances_a_consistent_run():
    from main import reconcile_discovery_counts

    counters = {
        "cards_parsed": 48,
        "cards_duplicate_in_search": 13,
        "cards_rejected_remote": 27,
        "cards_below_min_salary": 0,
        "cards_accepted": 8,
        "jobs_yielded": 6,
        "jobs_dropped_budget": 2,
    }
    result = reconcile_discovery_counts(
        counters,
        discovered=5,
        recorded=3,
        duplicates=2,
        rejected_non_remote=0,
        dropped_by_cap=1,
    )
    assert result["balanced"] is True
    assert result["cards_balanced"] is True
    assert result["accepted_balanced"] is True
    assert result["yielded_balanced"] is True


def test_reconciliation_helper_flags_a_lost_card():
    from main import reconcile_discovery_counts

    counters = {
        "cards_parsed": 48,
        "cards_duplicate_in_search": 13,
        "cards_rejected_remote": 27,
        "cards_below_min_salary": 0,
        "cards_accepted": 8,
        "jobs_yielded": 6,
        "jobs_dropped_budget": 2,
    }
    result = reconcile_discovery_counts(
        counters,
        discovered=5,
        recorded=3,
        duplicates=2,
        rejected_non_remote=0,
        dropped_by_cap=0,  # a yielded job that nobody accounted for
    )
    assert result["balanced"] is False
    assert result["yielded_balanced"] is False


@pytest.mark.parametrize("bad_value", [-1, 0, "all"])
def test_budget_zero_does_not_trigger_the_budget_path(monkeypatch, bad_value):
    """``max_jobs_to_discover`` of 0/None means "no budget", not "stop now"."""
    cards = [_card("aaa111", "Remote Engineer")]
    board = _board(_page(cards), monkeypatch)
    jobs = list(
        board.stream_jobs(
            keywords=["x"], location="", remote_only=False,
            max_pages_per_keyword=1,
            max_jobs_to_discover=bad_value,
        )
    )
    assert len(jobs) == 1
    assert board.outcome_counters()["jobs_dropped_budget"] == 0
