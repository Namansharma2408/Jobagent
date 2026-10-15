"""Persistent people queue + strict exploration gate.

Covers the mandatory behaviours of the queue-first People Outreach
orchestration:

- every discovered candidate is persisted immediately and durably,
- one candidate has at most one actionable queue entry,
- multiple companies may reference the same candidate without losing
  provenance,
- an interrupted run preserves every persisted queue entry,
- a new exploration is refused while any unresolved queue entry exists,
- blocked and error entries keep the gate closed until handled,
- the gate is enforced in the orchestration/service layer, not only in
  the CLI,
- concurrent exploration requests cannot overlap (database run lock),
- queue updates are transactional and recoverable,
- LinkedIn protection signals halt live activity and preserve queue state,
- unknown action outcomes are never silently marked successful,
- reconciliation is idempotent and never replays outreach actions,
- historical resolved candidates remain queryable.

No test performs a real LinkedIn action: browser interactions are mocked
and every database is a temporary file.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

import apps.outreach.people_workflow as people_workflow
from apps.outreach.people_store import (
    CANDIDATE_STATUSES,
    InvalidCandidateTransition,
    PeopleCandidateStore,
)
from apps.outreach.people_workflow import CompanyPeopleWorkflow
from apps.pacing.linkedin import (
    LinkedInEvent,
    LinkedInProtectionError,
    LinkedInSignal,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ACME = "https://www.linkedin.com/company/acme/"
BETA = "https://www.linkedin.com/company/beta/"

P1 = "https://www.linkedin.com/in/example-one/"
P2 = "https://www.linkedin.com/in/example-two/"
P3 = "https://www.linkedin.com/in/example-three/"


class _FakePage:
    """Minimal stand-in for a Playwright page.

    ``protection`` (when set) raises a LinkedInProtectionError from goto,
    simulating LinkedIn raising a protection signal.
    """

    def __init__(self, protection: Exception | None = None) -> None:
        self.url = "https://www.linkedin.com/company/acme/"
        self.protection = protection
        self.goto_calls = 0

    def goto(self, *args, **kwargs):
        self.goto_calls += 1
        if self.protection is not None:
            raise self.protection

    @property
    def content(self):  # pragma: no cover - only reached in live navigation
        raise RuntimeError("_FakePage has no DOM content")


class _Delay:
    min_ms = 0
    max_ms = 0


class _Config:
    """Attribute bag standing in for PeopleCampaignConfig."""

    dry_run = False
    review_mode = False
    max_companies_per_run = 5
    max_profiles_to_visit_per_run = 10
    connection_send_without_note = True
    company_input_file = ""
    log_path = ""
    provider = "linkedin"

    def delay_for(self, key):
        return _Delay()


class _Pacing:
    def wait(self, *args, **kwargs):
        return None


def _store(tmp_path: Path) -> PeopleCandidateStore:
    return PeopleCandidateStore(tmp_path / "people.db")


def _discover(
    store: PeopleCandidateStore,
    profile_url: str,
    *,
    name: str = "Example Person",
    title: str = "Software Engineer",
    company: str = "acme",
) -> None:
    store.upsert_discovery(
        [{"profile_url": profile_url, "name": name, "title": title}],
        company=company,
    )


def _discover_and_classify(
    store: PeopleCandidateStore,
    profile_url: str,
    *,
    name: str = "Example Person",
    category: str = "ENGINEERING",
    confidence: float = 0.95,
    company: str = "acme",
) -> None:
    _discover(store, profile_url, name=name, company=company)
    store.upsert_classification(
        profile_url,
        category=category,
        score=0,
        reason="matched campaign ontology",
        confidence=confidence,
        status="classified",
    )


def _workflow(page, store) -> CompanyPeopleWorkflow:
    return CompanyPeopleWorkflow(
        page=page,
        store=store,
        config=_Config(),
        pacing=_Pacing(),
        outreach_logger=lambda *args, **kwargs: None,
    )


def _queue(store: PeopleCandidateStore, profile_url: str) -> None:
    store.safe_transition(profile_url, "queued")


def _protection_error() -> LinkedInProtectionError:
    return LinkedInProtectionError(
        LinkedInSignal(
            event=LinkedInEvent.SUSPICIOUS_ACTIVITY,
            matched_text="suspicious activity",
        )
    )


# ---------------------------------------------------------------------------
# 1. Immediate, durable persistence
# ---------------------------------------------------------------------------


def test_discovered_candidate_is_persisted_immediately(tmp_path: Path) -> None:
    store = _store(tmp_path)

    _discover(store, P1)

    # Durable: a brand-new store over the same file sees the row.
    reopened = PeopleCandidateStore(tmp_path / "people.db")
    row = reopened.get(P1)

    assert row is not None
    assert row["name"] == "Example Person"
    assert row["title"] == "Software Engineer"
    assert row["company"] == "acme"
    assert row["status"] in CANDIDATE_STATUSES
    assert row["discovered_at"] is not None


def test_discovery_persists_all_records(tmp_path: Path) -> None:
    store = _store(tmp_path)

    store.upsert_discovery(
        [
            {"profile_url": P1, "name": "One", "title": "Software Engineer"},
            {"profile_url": P2, "name": "Two", "title": "SRE"},
            {"profile_url": P3, "name": "Three", "title": "Recruiter"},
        ],
        company="acme",
    )

    counts = store.queue_counts_by_state()
    assert counts.get("discovered", 0) == 3


def test_classification_persists_provenance(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _discover(store, P1, title="Senior Software Engineer")

    store.upsert_classification(
        P1,
        category="ENGINEERING",
        score=88,
        reason="leadership phrase",
        confidence=0.95,
        status="classified",
        method="RULE",
        evidence="Senior Software Engineer",
        classifier_version="test-version",
        evidence_hash="abc123",
    )

    row = store.get(P1)
    assert row is not None
    assert row["category"] == "ENGINEERING"
    assert row["classification_method"] == "RULE"
    assert row["classifier_version"] == "test-version"
    assert row["evidence"] == "Senior Software Engineer"
    assert row["evidence_hash"] == "abc123"


# ---------------------------------------------------------------------------
# 2. Deduplication / single actionable entry
# ---------------------------------------------------------------------------


def test_duplicate_profile_urls_create_no_duplicate_queue_entries(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)

    for _ in range(3):
        _discover_and_classify(store, P1)

    report = store.reconciliation_report()
    assert report["total_candidates_in_db"] == 1
    assert report["unique_profile_urls"] == 1
    assert report["deduplication_issue"] == 0

    _queue(store, P1)
    _queue(store, P1)

    assert store.queue_counts_by_state()["queued"] == 1


def test_url_variants_do_not_create_second_identity(tmp_path: Path) -> None:
    """A trailing-slash / query-string variant is the same person."""
    store = _store(tmp_path)

    _discover(store, "https://www.linkedin.com/in/example-one")
    _discover(store, "https://www.linkedin.com/in/example-one/")

    report = store.reconciliation_report()
    assert report["total_candidates_in_db"] == 1
    assert report["unique_profile_urls"] == 1


def test_normalization_migrates_legacy_keys(tmp_path: Path) -> None:
    """Stores self-heal legacy non-canonical keys on open."""
    db_path = tmp_path / "people.db"
    store = _store(tmp_path)

    # Insert a legacy key directly, then reopen: the constructor must
    # normalize it to the canonical form instead of keeping two identities.
    with store._lock, store._connect() as conn:
        conn.execute(
            "INSERT INTO linkedin_people_candidates (profile_url, name, status) "
            "VALUES (?, ?, 'discovered')",
            ("https://linkedin.com/in/legacy-person", "Legacy Person"),
        )
        conn.commit()

    reopened = PeopleCandidateStore(db_path)
    row = reopened.get("https://www.linkedin.com/in/legacy-person/")
    assert row is not None
    assert row["name"] == "Legacy Person"
    assert reopened.reconciliation_report()["total_candidates_in_db"] == 1


# ---------------------------------------------------------------------------
# 3. Multi-company provenance
# ---------------------------------------------------------------------------


def test_multiple_companies_reference_same_candidate_without_losing_provenance(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)

    _discover(store, P1, company="acme")
    _discover(store, P1, company="beta")
    _discover(store, P1, company="gamma")

    row = store.get(P1)
    assert row is not None

    import json

    companies = json.loads(row["metadata_json"]).get("companies")
    assert companies is not None
    assert set(companies) == {"acme", "beta", "gamma"}

    # Still exactly one candidate row: provenance is metadata, not a new queue.
    assert store.reconciliation_report()["total_candidates_in_db"] == 1


# ---------------------------------------------------------------------------
# 4. Interruption recovery
# ---------------------------------------------------------------------------


def test_interrupted_run_preserves_every_persisted_queue_entry(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)

    profiles = [P1, P2, P3]
    for index, profile in enumerate(profiles):
        _discover_and_classify(store, profile, name=f"Person {index}")
        _queue(store, profile)

    # Simulate the process dying right here: nothing is cleaned up, nothing
    # is lost, and a fresh process sees the full queue.
    del store

    recovered = PeopleCandidateStore(tmp_path / "people.db")
    assert recovered.queue_counts_by_state().get("queued", 0) == 3
    assert recovered.has_outstanding_work() is True

    outstanding_urls = {c["profile_url"] for c in recovered.get_outstanding()}
    assert outstanding_urls == set(profiles)


def test_queue_state_survives_process_restart(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    del store

    reopened = PeopleCandidateStore(tmp_path / "people.db")
    row = reopened.get(P1)
    assert row is not None
    assert row["status"] == "in_review"
    assert reopened.can_start_exploration()[0] is False


# ---------------------------------------------------------------------------
# 5. / 6. Gate: unresolved blocks, resolved/skipped permits
# ---------------------------------------------------------------------------


def test_new_exploration_rejected_when_unresolved_queue_entry_exists(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)

    workflow = _workflow(_FakePage(), store)
    summary = workflow.run([ACME])

    assert summary["halted"] is True
    assert summary["halt_reason"] == "exploration_blocked_outstanding_queue"
    assert any("Exploration blocked" in error for error in summary["errors"])
    # The gate is honest about what is outstanding.
    assert "classified" in summary["errors"][0]


@pytest.mark.parametrize("terminal_state", ["resolved", "skipped"])
def test_new_exploration_permitted_when_all_entries_are_terminal(
    tmp_path: Path,
    terminal_state: str,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, terminal_state)

    may_start, outstanding = store.can_start_exploration()
    assert may_start is True
    assert outstanding == {}

    workflow = _workflow(_FakePage(), store)
    summary = workflow.run([ACME])
    assert summary["halt_reason"] != "exploration_blocked_outstanding_queue"


def test_gate_blocks_until_every_outstanding_entry_is_resolved(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _discover_and_classify(store, P2, name="Two")

    for profile in (P1, P2):
        _queue(store, profile)
        store.safe_transition(profile, "in_review")

    # One resolved is not enough: the other still blocks the gate.
    store.safe_transition(P1, "resolved")
    assert store.can_start_exploration()[0] is False

    store.safe_transition(P2, "skipped")
    assert store.can_start_exploration()[0] is True


def test_terminal_candidates_do_not_block_the_gate(tmp_path: Path) -> None:
    """Resolved/skipped history is outstanding-free by definition."""
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, "resolved")

    _discover_and_classify(store, P2, name="Two")
    _queue(store, P2)
    store.safe_transition(P2, "in_review")
    store.safe_transition(P2, "skipped")

    report = store.reconciliation_report()
    assert report["resolved_and_skipped"] == 2
    assert report["outstanding"] == 0
    assert store.can_start_exploration()[0] is True


# ---------------------------------------------------------------------------
# 7. Blocked / error entries keep the gate closed
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("blocking_state", ["blocked", "error"])
def test_blocked_and_error_entries_prevent_next_run(
    tmp_path: Path,
    blocking_state: str,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, blocking_state)

    assert store.has_outstanding_work() is True

    may_start, outstanding = store.can_start_exploration()
    assert may_start is False
    assert outstanding.get(blocking_state) == 1

    workflow = _workflow(_FakePage(), store)
    summary = workflow.run([ACME])
    assert summary["halted"] is True
    assert summary["halt_reason"] == "exploration_blocked_outstanding_queue"


def test_blocked_entry_cannot_silently_disappear(tmp_path: Path) -> None:
    """A BLOCKED item needs an explicit decision; it is never auto-dropped."""
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, "blocked")

    # Still present, still queryable, still blocking.
    assert store.get(P1)["status"] == "blocked"
    assert store.can_start_exploration()[0] is False

    # Only an explicit user decision clears it.
    assert store.safe_transition(P1, "resolved") is None
    assert store.can_start_exploration()[0] is True

    # And the candidate survives resolution with its data intact.
    row = store.get(P1)
    assert row["name"] == "Example Person"
    assert row["category"] == "ENGINEERING"


# ---------------------------------------------------------------------------
# 8. Gate enforced in the service layer (not only the CLI)
# ---------------------------------------------------------------------------


def test_gate_cannot_be_bypassed_by_lower_level_service(tmp_path: Path) -> None:
    """Calling process_company() directly still faces the gate."""
    store = _store(tmp_path)
    _discover_and_classify(store, P1)

    workflow = _workflow(_FakePage(), store)
    result = workflow.process_company(ACME)

    assert result.errors
    assert any(
        error.startswith("EXPLORATION_BLOCKED") for error in result.errors
    )
    # No navigation happened: the page was never touched.
    assert workflow.page.goto_calls == 0


def test_gate_also_enforced_inside_run_exploration(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)

    workflow = _workflow(_FakePage(), store)
    summary = workflow._run_exploration([ACME])

    assert summary["halted"] is True
    assert summary["halt_reason"] == "exploration_blocked_outstanding_queue"


# ---------------------------------------------------------------------------
# 9. Concurrency control
# ---------------------------------------------------------------------------


def test_concurrent_starts_cannot_launch_overlapping_explorations(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)

    first_owner = "run-a"
    acquired_a, message_a = store.acquire_exploration_lock(first_owner)
    assert acquired_a is True, message_a

    second_owner = "run-b"
    acquired_b, message_b = store.acquire_exploration_lock(second_owner)
    assert acquired_b is False
    assert first_owner in message_b

    lock_state = store.exploration_lock_state()
    assert lock_state is not None
    assert lock_state["owner"] == first_owner

    assert store.release_exploration_lock(first_owner) is True
    assert store.exploration_lock_state() is None

    acquired_again, _ = store.acquire_exploration_lock(second_owner)
    assert acquired_again is True


def test_lock_cannot_be_released_by_a_stranger(tmp_path: Path) -> None:
    store = _store(tmp_path)

    assert store.acquire_exploration_lock("owner-a")[0] is True
    assert store.release_exploration_lock("owner-b") is False
    assert store.exploration_lock_state() is not None


def test_expired_lock_can_be_taken_over_after_a_crash(tmp_path: Path) -> None:
    """A crashed run cannot block the campaign forever."""
    store = _store(tmp_path)

    assert store.acquire_exploration_lock("crashed-run", ttl_s=0.05)[0] is True
    time.sleep(0.1)

    assert store.exploration_lock_state() is None
    recovered, _ = store.acquire_exploration_lock("fresh-run")
    assert recovered is True


def test_run_releases_lock_even_when_body_raises(tmp_path: Path) -> None:
    store = _store(tmp_path)
    workflow = _workflow(_FakePage(), store)

    def _boom(*args, **kwargs):
        raise RuntimeError("browser exploded")

    workflow._run_exploration = _boom  # type: ignore[assignment]

    with pytest.raises(RuntimeError):
        workflow.run([ACME])

    assert store.exploration_lock_state() is None


def test_parallel_workflow_runs_only_one_explores(tmp_path: Path) -> None:
    """Two threads racing run(): exactly one explores at a time."""
    store = _store(tmp_path)
    workflow = _workflow(_FakePage(), store)

    results: list[dict] = []
    barrier = threading.Barrier(2)

    def _start() -> None:
        barrier.wait(timeout=5)
        results.append(workflow.run([ACME]))

    threads = [threading.Thread(target=_start) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)

    assert len(results) == 2
    reasons = {r["halt_reason"] for r in results}
    assert "exploration_already_running" in reasons
    # The winner actually ran (its halt_reason is not the lock).
    assert any(r["halt_reason"] != "exploration_already_running" for r in results)
    # Nobody left the lock behind.
    assert store.exploration_lock_state() is None


# ---------------------------------------------------------------------------
# 10. Transactional / recoverable updates
# ---------------------------------------------------------------------------


def test_invalid_transition_is_rejected_and_state_is_unchanged(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, "resolved")

    # Terminal states are immutable: a re-queue attempt must be refused.
    error = store.safe_transition(P1, "queued")
    assert error is not None
    assert "Invalid transition" in error
    assert store.get(P1)["status"] == "resolved"


def test_transition_to_unknown_candidate_is_rejected(tmp_path: Path) -> None:
    store = _store(tmp_path)
    error = store.safe_transition(
        "https://www.linkedin.com/in/never-seen/", "queued"
    )
    assert error is not None
    assert "not found" in error


def test_queue_update_failure_rolls_back(tmp_path: Path, monkeypatch) -> None:
    """A failing write leaves the previous state intact."""
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)

    real_connect = store._connect

    class _FailingConnection:
        def __init__(self, inner):
            self._inner = inner

        def __enter__(self):
            self._inner.__enter__()
            return self

        def __exit__(self, *exc):
            return self._inner.__exit__(*exc)

        def execute(self, *args, **kwargs):
            sql = args[0] if args else ""
            if isinstance(sql, str) and sql.strip().upper().startswith("UPDATE"):
                raise RuntimeError("disk failure")
            return self._inner.execute(*args, **kwargs)

        def rollback(self):
            return self._inner.rollback()

        def commit(self):
            return self._inner.commit()

        def __getattr__(self, name):
            return getattr(self._inner, name)

    monkeypatch.setattr(
        store, "_connect", lambda: _FailingConnection(real_connect())
    )

    error = store.safe_transition(P1, "in_review")
    assert error is not None
    assert "database error" in error

    monkeypatch.undo()
    assert store.get(P1)["status"] == "queued"


# ---------------------------------------------------------------------------
# 11. Protection signals halt outreach, preserve queue state
# ---------------------------------------------------------------------------


def test_protection_signal_halts_and_preserves_queue(tmp_path: Path) -> None:
    """A protection signal stops live activity without losing candidates."""
    store = _store(tmp_path)
    # Terminal history so the gate lets the run start.
    _discover_and_classify(store, P1, name="Already Done")
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, "resolved")

    before = store.get(P1)

    workflow = _workflow(_FakePage(protection=_protection_error()), store)
    summary = workflow.run([ACME, BETA])

    assert summary["halted"] is True
    assert summary["halt_reason"] == "suspicious_activity"
    assert "suspicious_activity" in summary["errors"]

    # No retry, no bypass: navigation stopped at the first company.
    assert workflow.page.goto_calls == 1

    # Queue state is preserved exactly as it was.
    after = store.get(P1)
    assert after is not None
    for field in ("status", "connection_state", "request_timestamp"):
        assert after[field] == before[field]

    assert store.can_start_exploration()[0] is True


def test_protection_signal_during_outreach_leaves_remaining_candidates(
    tmp_path: Path,
) -> None:
    """Outreach stops on the first protected profile; the rest stay queued."""
    store = _store(tmp_path)
    for profile in (P1, P2, P3):
        _discover_and_classify(store, profile, name=profile.rsplit("/", 2)[-2])
        _queue(store, profile)
        store.safe_transition(profile, "in_review")

    workflow = _workflow(_FakePage(protection=_protection_error()), store)

    outcomes = workflow.send_connection_requests(
        [
            people_workflow.RankedCandidate(
                name="Example One",
                profile_url=P1,
                title="Software Engineer",
                category=people_workflow.RoleCategory.ENGINEERING,
                score=95,
                reason="test",
                confidence=0.95,
            ),
            people_workflow.RankedCandidate(
                name="Example Two",
                profile_url=P2,
                title="Site Reliability Engineer",
                category=people_workflow.RoleCategory.ENGINEERING,
                score=58,
                reason="test",
                confidence=0.95,
            ),
        ],
        dry_run=False,
    )

    assert workflow.halted is True
    assert workflow.page.goto_calls == 1  # stopped at the first profile

    # The untouched candidate is still waiting in the queue, never lost.
    remaining = {c["profile_url"] for c in store.candidates_by_status("in_review")}
    assert P2 in remaining
    assert P1 not in remaining  # recorded as failed by the stop


# ---------------------------------------------------------------------------
# 12. Unknown outcomes never marked successful
# ---------------------------------------------------------------------------


def test_unknown_action_outcome_is_never_marked_successful(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _queue(store, P1)

    # 'requested' demands an observed PENDING state AND a timestamp.
    with pytest.raises(InvalidCandidateTransition):
        store.set_status(P1, "requested")

    with pytest.raises(InvalidCandidateTransition):
        store.set_status(P1, "requested", connection_state="NOT_CONNECTED")

    # 'connected' demands an observed CONNECTED state.
    with pytest.raises(InvalidCandidateTransition):
        store.set_status(P1, "connected")

    assert store.get(P1)["status"] == "queued"


def test_observation_error_does_not_invent_a_success(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    store.upsert_classification(
        P1,
        category="UNKNOWN",
        score=0,
        reason="insufficient evidence",
        confidence=0.4,
        status="unknown",
    )

    store.record_observation_error(P1, last_error="gateway timeout")

    row = store.get(P1)
    assert row["status"] == "unknown"
    assert row["last_error"] == "gateway timeout"


# ---------------------------------------------------------------------------
# 13. Reconciliation idempotency
# ---------------------------------------------------------------------------


def test_reconciliation_is_idempotent_and_does_not_replay_actions(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)
    _discover_and_classify(store, P2, name="Two")
    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, "resolved")

    first = store.reconciliation_report()
    second = store.reconciliation_report()

    first.pop("report_timestamp", None)
    second.pop("report_timestamp", None)

    assert first == second
    assert first["total_candidates_in_db"] == 2
    assert first["resolved_and_skipped"] == 1
    assert first["outstanding"] == 1
    # Read-only: no connection states invented, no records changed.
    assert first["connection_request_results"] == {}

    third = store.reconciliation_report()
    assert third["total_candidates_in_db"] == 2


def test_reconciliation_reports_discrepancy_for_unranked_eligible(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)

    report = store.reconciliation_report()
    assert report["eligible_candidates"] == 1
    assert report["discrepancy_eligible_but_unranked"] == 1


# ---------------------------------------------------------------------------
# 14. Historical resolved candidates remain queryable
# ---------------------------------------------------------------------------


def test_historical_resolved_candidates_remain_queryable(tmp_path: Path) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1, name="Resolved Person")

    _queue(store, P1)
    store.safe_transition(P1, "in_review")
    store.safe_transition(P1, "resolved")

    # Resolving must never delete candidate data or history.
    row = store.get(P1)
    assert row is not None
    assert row["status"] == "resolved"
    assert row["name"] == "Resolved Person"
    assert row["category"] == "ENGINEERING"
    assert row["confidence"] == 0.95

    resolved = store.candidates_by_status("resolved")
    assert [c["profile_url"] for c in resolved] == [P1]

    assert store.reconciliation_report()["total_candidates_in_db"] == 1


def test_resolved_history_across_many_runs_stays_queryable(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)

    for index in range(5):
        profile = f"https://www.linkedin.com/in/person-{index}/"
        _discover_and_classify(store, profile, name=f"Person {index}")
        _queue(store, profile)
        store.safe_transition(profile, "in_review")
        store.safe_transition(
            profile, "resolved" if index % 2 == 0 else "skipped"
        )

    report = store.reconciliation_report()
    assert report["total_candidates_in_db"] == 5
    assert report["resolved_and_skipped"] == 5
    assert report["outstanding"] == 0
    assert len(store.candidates_by_status("resolved")) == 3
    assert len(store.candidates_by_status("skipped")) == 2


# ---------------------------------------------------------------------------
# Finalization steps of the orchestration sequence
# ---------------------------------------------------------------------------


def test_finalize_and_process_queue_promote_new_candidates(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    _discover_and_classify(store, P1)

    workflow = _workflow(_FakePage(), store)

    workflow._finalize_exploration()
    assert store.get(P1)["status"] == "queued"

    workflow._process_new_queue()
    assert store.get(P1)["status"] == "in_review"

    # Terminal items are never revived by finalization.
    store.safe_transition(P1, "resolved")
    workflow._finalize_exploration()
    workflow._process_new_queue()
    assert store.get(P1)["status"] == "resolved"
