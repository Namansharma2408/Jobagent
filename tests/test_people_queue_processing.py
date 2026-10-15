"""Queue-processing workflow tests: schema, batches, resume, manual review, gate.

All databases are temporary files; production data is never touched.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

import main as main_mod
from apps.outreach.people_store import (
    CANDIDATE_STATUSES,
    PEOPLE_SCHEMA_VERSION,
    PeopleCandidateStore,
)
from apps.outreach.people_workflow import process_persisted_queue


def _store(tmp_path: Path) -> PeopleCandidateStore:
    return PeopleCandidateStore(tmp_path / "people.db")


def _discover(store: PeopleCandidateStore, url: str, **kw) -> None:
    store.upsert_discovery(
        [{"profile_url": url, "name": kw.get("name", "Person"),
          "title": kw.get("title", "Software Engineer")}],
        company=kw.get("company", "acme"),
    )


def _classify(store: PeopleCandidateStore, url: str, status: str = "classified") -> None:
    store.upsert_classification(
        url, category="ENGINEERING", score=80, reason="eng",
        confidence=0.9, status=status,
    )


def _seed_queued(store: PeopleCandidateStore, url: str) -> None:
    _discover(store, url)
    _classify(store, url)
    assert store.safe_transition(url, "queued") is None


def _seed_failed(store: PeopleCandidateStore, url: str, err: str = "boom") -> None:
    _discover(store, url)
    _classify(store, url)
    assert store.safe_transition(url, "queued") is None
    store.set_status(url, "in_review")
    # in_review -> failed is allowed and keeps the error visible.
    assert store.safe_transition(url, "failed", last_error=err) is None


P = "https://www.linkedin.com/in/person-{}/"


# --- schema: no reviewed_at, existing columns preserved --------------------

def test_schema_has_no_reviewed_at_and_has_expected_columns(tmp_path: Path) -> None:
    store = _store(tmp_path)
    cols = {
        row[1]
        for row in sqlite3.connect(store.db_path).execute(
            "PRAGMA table_info(linkedin_people_candidates)"
        ).fetchall()
    }
    assert "reviewed_at" not in cols
    for expected in (
        "profile_url", "name", "title", "category", "score", "reason",
        "confidence", "company", "processed_at", "status", "connection_state",
        "last_error", "exclusion_reason", "metadata_json",
        "classification_method", "classifier_version", "evidence",
        "evidence_hash",
    ):
        assert expected in cols


def test_migration_ledger_is_versioned_and_non_destructive(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _seed_queued(store, P.format("a"))
    before = store.counts_by_status()
    status = store.migration_status()
    assert status["current_version"] == PEOPLE_SCHEMA_VERSION
    assert PEOPLE_SCHEMA_VERSION in status["applied_versions"]
    # Reopening (migration rerun) preserves every row.
    reopened = PeopleCandidateStore(tmp_path / "people.db")
    assert reopened.counts_by_status() == before


def test_review_states_are_supported_by_the_state_machine(tmp_path: Path) -> None:
    for state in ("in_review", "resolved", "skipped"):
        assert state in CANDIDATE_STATUSES
    store = _store(tmp_path)
    url = P.format("sm")
    _seed_queued(store, url)
    assert store.safe_transition(url, "in_review") is None
    assert store.safe_transition(url, "resolved") is None
    assert store.get(url)["status"] == "resolved"


# --- genuine batch processing: preservation, no blind flip ------------------

def test_resume_moves_queued_to_review_and_preserves_data(tmp_path: Path) -> None:
    store = _store(tmp_path)
    url = P.format("q1")
    _discover(store, url, name="Ada", title="Backend Engineer", company="acme")
    _classify(store, url)
    assert store.safe_transition(url, "queued") is None
    before = store.get(url)
    summary = process_persisted_queue(store, batch_size=10)
    assert summary["moved_to_review"] == 1
    after = store.get(url)
    assert after["status"] == "in_review"
    for field in ("name", "title", "company", "category", "score",
                  "reason", "confidence", "metadata_json"):
        assert after[field] == before[field]


def test_resume_promotes_classified_and_requeues_failed(tmp_path: Path) -> None:
    store = _store(tmp_path)
    c_url, f_url = P.format("c"), P.format("f")
    _discover(store, c_url)
    _classify(store, c_url, status="classified")
    _seed_failed(store, f_url, err="authwall")
    failed_before = store.get(f_url)
    summary = process_persisted_queue(store, batch_size=10)
    assert store.get(c_url)["status"] == "in_review"
    assert summary["promoted_classified_to_queued"] == 1
    assert store.get(f_url)["status"] == "in_review"
    # Failed-item diagnostics are preserved for the human reviewer.
    assert store.get(f_url)["last_error"] == failed_before["last_error"]
    assert summary["requeued_failed_to_review"] == 1


def test_resume_uses_batches_and_limit(tmp_path: Path) -> None:
    store = _store(tmp_path)
    for i in range(5):
        _seed_queued(store, P.format(f"b{i}"))
    first = process_persisted_queue(store, batch_size=2, limit=2)
    assert first["moved_to_review"] == 2
    assert first["batches"] == 1
    assert store.queue_counts_by_state().get("queued", 0) == 3
    second = process_persisted_queue(store, batch_size=2)
    assert second["moved_to_review"] == 3
    assert store.queue_counts_by_state().get("queued", 0) == 0


def test_interruption_and_resume_loses_nothing(tmp_path: Path) -> None:
    store = _store(tmp_path)
    urls = [P.format(f"r{i}") for i in range(4)]
    for url in urls:
        _seed_queued(store, url)
    # Simulate a kill after a partial pass (limit=2), then resume.
    partial = process_persisted_queue(store, batch_size=25, limit=2)
    assert partial["moved_to_review"] == 2
    assert store.queue_counts_by_state().get("queued", 0) == 2
    assert store.queue_counts_by_state().get("in_review", 0) == 2
    del store  # process "dies"; fresh process reopens the same file.
    resumed = PeopleCandidateStore(tmp_path / "people.db")
    summary = process_persisted_queue(resumed, batch_size=25)
    assert summary["moved_to_review"] == 2
    assert resumed.queue_counts_by_state().get("queued", 0) == 0
    assert resumed.queue_counts_by_state().get("in_review", 0) == 4
    assert resumed.reconciliation_report()["total_candidates_in_db"] == 4


def test_per_candidate_error_does_not_abort_batch(tmp_path: Path, monkeypatch) -> None:
    store = _store(tmp_path)
    good, bad = P.format("good"), P.format("bad")
    _seed_queued(store, good)
    _seed_queued(store, bad)
    real = store.safe_transition

    def _flaky(profile_url: str, to_status: str, **kw):
        if "bad" in profile_url:
            raise RuntimeError("disk wobble")
        return real(profile_url, to_status, **kw)

    monkeypatch.setattr(store, "safe_transition", _flaky)
    summary = process_persisted_queue(store, batch_size=10)
    assert summary["moved_to_review"] == 1
    assert len(summary["errors"]) == 1
    assert "bad" in summary["errors"][0]["profile_url"]
    monkeypatch.undo()
    # The good row advanced; the bad row is still visible for retry/review.
    assert store.get(good)["status"] == "in_review"
    assert store.get(bad)["status"] == "queued"


def test_processor_never_sends_connection_requests(tmp_path: Path, monkeypatch) -> None:
    import apps.outreach.people_workflow as workflow_mod

    store = _store(tmp_path)
    _seed_queued(store, P.format("nc"))
    called = []

    def _boom(*args, **kwargs):
        called.append(True)
        raise AssertionError("connection requests must stay manual")

    monkeypatch.setattr(workflow_mod.CompanyPeopleWorkflow, "send_connection_requests", _boom)
    process_persisted_queue(store, batch_size=10)
    assert called == []
    assert store.get(P.format("nc"))["status"] == "in_review"


# --- manual resolution / skip with explicit reason --------------------------

def test_resolve_and_skip_require_reason_and_review_state(tmp_path: Path) -> None:
    store = _store(tmp_path)
    url = P.format("m")
    _seed_queued(store, url)
    with pytest.raises(ValueError):
        store.resolve_candidate(url, reason="  ")
    with pytest.raises(ValueError):
        store.skip_candidate(url, reason="")
    # queued -> resolved directly is rejected: review first, no blind gate clear.
    with pytest.raises(Exception):
        store.resolve_candidate(url, reason="looks good")
    assert store.safe_transition(url, "in_review") is None
    store.resolve_candidate(url, reason="hiring manager, will message manually")
    row = store.get(url)
    assert row["status"] == "resolved"
    assert "hiring manager" in (row["exclusion_reason"] or "")
    history = json.loads(row["metadata_json"])
    assert history["last_manual_decision"]["reason"].startswith("hiring manager")

    url2 = P.format("m2")
    _seed_queued(store, url2)
    assert store.safe_transition(url2, "in_review") is None
    store.skip_candidate(url2, reason="not relevant to campaign")
    assert store.get(url2)["status"] == "skipped"


def test_terminal_states_are_immutable(tmp_path: Path) -> None:
    store = _store(tmp_path)
    url = P.format("t")
    _seed_queued(store, url)
    assert store.safe_transition(url, "in_review") is None
    store.resolve_candidate(url, reason="done")
    assert store.safe_transition(url, "queued") is not None
    assert store.get(url)["status"] == "resolved"


# --- exploration gate --------------------------------------------------------

def test_gate_counts_update_after_each_operation(tmp_path: Path) -> None:
    store = _store(tmp_path)
    urls = [P.format(f"g{i}") for i in range(3)]
    for url in urls:
        _seed_queued(store, url)
    may_start, counts = store.can_start_exploration()
    assert may_start is False
    assert counts.get("queued", 0) == 3
    process_persisted_queue(store, batch_size=10)
    may_start, counts = store.can_start_exploration()
    assert may_start is False  # in_review still outstanding: no blind clear.
    assert counts.get("in_review", 0) == 3
    for i, url in enumerate(urls):
        if i % 2 == 0:
            store.resolve_candidate(url, reason=f"ok {i}")
        else:
            store.skip_candidate(url, reason=f"skip {i}")
    may_start, counts = store.can_start_exploration()
    assert may_start is True
    assert counts == {}


def test_review_listing_shows_outstanding(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _seed_queued(store, P.format("v1"))
    review = store.list_for_review(limit=10)
    assert len(review) == 1
    assert review[0]["status"] == "queued"


# --- CLI wiring (no browser, no production writes) --------------------------

def test_cli_resume_does_not_use_reviewed_at(tmp_path: Path, monkeypatch, capsys) -> None:
    store = _store(tmp_path)
    _seed_queued(store, P.format("cli"))
    monkeypatch.setattr(
        "apps.outreach.people_store.PeopleCandidateStore", lambda *a, **k: store
    )
    import apps.outreach.people_store as store_mod

    monkeypatch.setattr(store_mod, "PeopleCandidateStore", lambda *a, **k: store)
    main_mod._people_queue_resume(store, batch_size=5)
    out = capsys.readouterr().out
    assert "moved_to_review=1" in out
    assert store.get(P.format("cli"))["status"] == "in_review"


def test_cli_manual_decision_requires_reason(tmp_path: Path, capsys) -> None:
    store = _store(tmp_path)
    _seed_queued(store, P.format("cli2"))
    rc = main_mod._people_manual_decision(
        store, profile_url=P.format("cli2"), action="resolved", reason=None
    )
    assert rc == 2
    assert store.get(P.format("cli2"))["status"] == "queued"
