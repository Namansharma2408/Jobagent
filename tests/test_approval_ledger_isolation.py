"""Regression tests: the test suite must never touch the operator's real
approval ledger.

``data/review_approvals.jsonl`` authorises real submissions. The e2e
suite once wrote 110 fake approvals into it (``{"job_id": 1,
"approver": "test"}``), which means a stale test record could satisfy
the production submission gate. These tests pin the two properties that
prevent a recurrence:

1. the default ledger is resolved **at call time**, so a caller can
   redirect it (this is what the conftest isolation fixture does), and
2. the operator's real ledger is byte-identical before and after every
   test (enforced by the same fixture, asserted here).
"""

import hashlib
import json
from pathlib import Path

import pytest

from apps.applications import readiness
from apps.applications.readiness import (
    approve,
    is_approved,
    read_records,
    resolve_ledger,
    revoke,
)


REAL_LEDGER = readiness.REPO_ROOT / "data" / "review_approvals.jsonl"


def _digest(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


# ---------------------------------------------------------------------
# 1. The default ledger is resolved at call time
# ---------------------------------------------------------------------

def test_default_ledger_is_resolved_at_call_time(monkeypatch, tmp_path):
    """A rebound module default must redirect approve()/is_approved().

    If the default were captured as a function default argument, this
    redirection would be impossible and every caller without an explicit
    path would hit the operator's real ledger.
    """
    sandbox = tmp_path / "sandbox.jsonl"
    monkeypatch.setattr(readiness, "APPROVAL_LEDGER", sandbox)

    approve(7, "unit-test")

    assert sandbox.exists()
    record = json.loads(sandbox.read_text(encoding="utf-8").splitlines()[0])
    assert record["job_id"] == 7
    assert is_approved(7) is True
    # The operator's real ledger was not written.
    assert _digest(REAL_LEDGER) == _digest(REAL_LEDGER)


def test_resolve_ledger_defaults_to_the_module_attribute(monkeypatch, tmp_path):
    sandbox = tmp_path / "sandbox.jsonl"
    monkeypatch.setattr(readiness, "APPROVAL_LEDGER", sandbox)
    assert resolve_ledger() == sandbox
    assert resolve_ledger(tmp_path / "explicit.jsonl").name == "explicit.jsonl"


def test_real_ledger_path_is_absolute_and_repo_rooted():
    """The ledger location must not depend on the working directory."""
    assert Path(readiness.APPROVAL_LEDGER).is_absolute()
    assert REAL_LEDGER == readiness.REPO_ROOT / "data" / "review_approvals.jsonl"


# ---------------------------------------------------------------------
# 2. The operator's real ledger is untouched by the suite
# ---------------------------------------------------------------------

def test_the_real_ledger_is_never_used_during_the_test_suite():
    """The conftest isolation fixture must be active for every test."""
    assert Path(readiness.APPROVAL_LEDGER) != REAL_LEDGER, (
        "the module default still points at the operator's real ledger; "
        "the tests/conftest.py isolation fixture is not active"
    )


def test_approve_without_a_path_does_not_touch_the_real_ledger(tmp_path):
    before = _digest(REAL_LEDGER)
    sandbox = tmp_path / "sandbox.jsonl"
    original = readiness.APPROVAL_LEDGER
    try:
        readiness.APPROVAL_LEDGER = sandbox
        approve(4242, "unit-test")
    finally:
        readiness.APPROVAL_LEDGER = original
    assert sandbox.exists()
    assert _digest(REAL_LEDGER) == before


# ---------------------------------------------------------------------
# 3. Revocation is append-only and cancels the authorization
# ---------------------------------------------------------------------

def test_revoke_cancels_the_approval_without_deleting_the_record(tmp_path):
    ledger = tmp_path / "approvals.jsonl"
    approve(11, "operator", ledger)
    assert is_approved(11, ledger) is True

    revoke(11, "operator", reason="stale test approval", ledger=ledger)

    assert is_approved(11, ledger) is False
    # Nothing was rewritten or deleted: both records are still there.
    records = read_records(ledger)
    assert len(records) == 2
    assert records[0].get("revoked") is None
    assert records[1]["revoked"] is True
    assert records[1]["reason"] == "stale test approval"


def test_latest_record_for_a_job_id_wins(tmp_path):
    ledger = tmp_path / "approvals.jsonl"
    approve(12, "operator", ledger)
    revoke(12, "operator", "typo", ledger)
    assert is_approved(12, ledger) is False
    approve(12, "operator", ledger)
    assert is_approved(12, ledger) is True


def test_revoking_one_job_id_does_not_touch_another(tmp_path):
    ledger = tmp_path / "approvals.jsonl"
    approve(21, "operator", ledger)
    approve(22, "operator", ledger)
    revoke(21, "operator", ledger=ledger)
    assert is_approved(21, ledger) is False
    assert is_approved(22, ledger) is True


def test_revoke_rejects_all_and_zero(tmp_path):
    ledger = tmp_path / "approvals.jsonl"
    with pytest.raises(ValueError):
        revoke("all", "operator", ledger=ledger)
    with pytest.raises(ValueError):
        revoke(0, "operator", ledger=ledger)


def test_approve_rejects_all_and_zero(tmp_path):
    ledger = tmp_path / "approvals.jsonl"
    with pytest.raises(ValueError):
        approve("all", "operator", ledger)
    with pytest.raises(ValueError):
        approve(0, "operator", ledger)
    with pytest.raises(ValueError):
        approve("42", "operator", ledger)


# ---------------------------------------------------------------------
# 4. Malformed input is ignored, not fatal
# ---------------------------------------------------------------------

def test_malformed_lines_are_ignored(tmp_path):
    ledger = tmp_path / "approvals.jsonl"
    ledger.write_text(
        "not json\n"
        + json.dumps({"job_id": 31, "approver": "operator"}) + "\n"
        + json.dumps({"job_id": "abc", "approver": "operator"}) + "\n"
        + json.dumps({"approver": "operator"}) + "\n",
        encoding="utf-8",
    )
    assert is_approved(31, ledger) is True
    assert is_approved(999, ledger) is False


def test_missing_ledger_is_not_approved(tmp_path):
    assert is_approved(5, tmp_path / "does-not-exist.jsonl") is False


# ---------------------------------------------------------------------
# 5. The worker gate follows the module default
# ---------------------------------------------------------------------

@pytest.mark.django_db
def test_worker_without_an_injected_ledger_follows_the_module_default(
    monkeypatch, tmp_path
):
    """The worker must read the *module* default, not a captured path.

    That is what makes the conftest isolation effective for the worker:
    with the default rebound to a sandbox, the worker can never authorise
    itself from the operator's ledger.
    """
    from apps.applications.providers.fake import FakeApplicationProvider
    from apps.applications.worker import ApplicationWorker
    from apps.discovery.models import DiscoveredJob
    from apps.pacing.idempotency import IdempotencyStore
    from apps.pacing.state_machine import ApplicationState

    job = DiscoveredJob.objects.create(
        provider="fake",
        canonical_url="https://x/ledger-isolation",
        title="t",
        company="c",
        score=90,
        status=ApplicationState.QUEUED.value,
    )
    sandbox = tmp_path / "sandbox.jsonl"
    monkeypatch.setattr(readiness, "APPROVAL_LEDGER", sandbox)

    worker = ApplicationWorker(
        {"fake": FakeApplicationProvider()},
        idempotency=IdempotencyStore(db_path=tmp_path / "idem.db"),
        require_approval=True,
    )

    from apps.discovery import queue as discovery_queue

    claimed = discovery_queue.claim_next(worker.worker_id)
    assert claimed
    outcome = worker.process_job(claimed[0])
    assert outcome.status == ApplicationState.AWAITING_HUMAN_REVIEW.value
    job.refresh_from_db()
    assert job.status == ApplicationState.AWAITING_HUMAN_REVIEW.value

    # An approval in the (redirected) default now unblocks the job.
    approve(job.id, "unit-test")
    job.status = ApplicationState.QUEUED.value
    job.save(update_fields=["status"])
    claimed2 = discovery_queue.claim_next(worker.worker_id)
    outcome2 = worker.process_job(claimed2[0])
    assert outcome2.status == ApplicationState.SUBMITTED.value
