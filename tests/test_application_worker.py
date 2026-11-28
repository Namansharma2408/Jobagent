import pytest

from apps.applications.providers.fake import FakeApplicationProvider
from apps.applications.worker import ApplicationWorker
from apps.discovery.models import DiscoveredJob
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.state_machine import ApplicationState
from apps.applications.readiness import approve


def _job():
    return DiscoveredJob.objects.create(
        provider="fake",
        canonical_url="https://x/1",
        title="t",
        company="c",
        score=90,
        status=ApplicationState.QUEUED.value,
    )


@pytest.mark.django_db
def test_worker_success(tmp_path):
    job = _job()
    store = IdempotencyStore(db_path=tmp_path / "idem.db")
    provider = FakeApplicationProvider()
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": provider}, idempotency=store, approval_ledger=ledger
    )
    job2 = queue_claim(worker)
    approve(job2.id, "test", ledger)
    outcome = worker.process_job(job2)
    assert outcome.status == "SUBMITTED"
    job.refresh_from_db()
    assert job.status == ApplicationState.SUBMITTED.value
    assert provider.applied == [job.id]


@pytest.mark.django_db
def test_worker_idempotent_second_run(tmp_path):
    job = _job()
    store = IdempotencyStore(db_path=tmp_path / "idem.db")
    provider = FakeApplicationProvider()
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": provider}, idempotency=store, approval_ledger=ledger
    )
    approve(job.id, "test", ledger)
    worker.process_job(job)
    # already approved above
    outcome2 = worker.process_job(job)
    assert outcome2.note == "already verified"
    assert len(provider.applied) == 1


@pytest.mark.django_db
def test_worker_unknown_submission_never_resubmitted(tmp_path):
    job = _job()
    store = IdempotencyStore(db_path=tmp_path / "idem.db")
    provider = FakeApplicationProvider(unknown=True)
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": provider}, idempotency=store, approval_ledger=ledger
    )
    approve(job.id, "test", ledger)
    outcome = worker.process_job(job)
    assert outcome.status == "UNKNOWN_SUBMISSION_STATE"
    job.refresh_from_db()
    assert job.status == ApplicationState.UNKNOWN_SUBMISSION_STATE.value
    assert job.submission_unknown is True
    # second attempt short-circuits as already-submitted (never resubmit)
    # already approved above
    outcome2 = worker.process_job(job)
    assert outcome2.note == "already verified"
    assert len(provider.applied) == 1


@pytest.mark.django_db
def test_worker_expired_job(tmp_path):
    job = _job()
    store = IdempotencyStore(db_path=tmp_path / "idem.db")
    provider = FakeApplicationProvider(revalidate_result="expired")
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": provider}, idempotency=store, approval_ledger=ledger
    )
    approve(job.id, "test", ledger)
    outcome = worker.process_job(job)
    assert outcome.status == "EXPIRED"
    job.refresh_from_db()
    assert job.status == ApplicationState.EXPIRED.value
    assert provider.applied == []


@pytest.mark.django_db
def test_worker_auth_required_goes_to_human(tmp_path):
    job = _job()
    store = IdempotencyStore(db_path=tmp_path / "idem.db")
    provider = FakeApplicationProvider(revalidate_result="auth_required")
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": provider}, idempotency=store, approval_ledger=ledger
    )
    approve(job.id, "test", ledger)
    outcome = worker.process_job(job)
    assert outcome.status == "REQUIRES_HUMAN"
    job.refresh_from_db()
    assert job.status == ApplicationState.REQUIRES_HUMAN.value


def queue_claim(worker):
    from apps.discovery import queue

    claimed = queue.claim_next(worker.worker_id)
    return claimed[0] if claimed else None


@pytest.mark.django_db
def test_worker_submits_without_approval_by_default(tmp_path):
    """Operator policy 2026-11-29: per-job approval is off unless configured."""
    job = _job()
    store = IdempotencyStore(db_path=tmp_path / "idem.db")
    provider = FakeApplicationProvider()
    worker = ApplicationWorker({"fake": provider}, idempotency=store, approval_ledger=tmp_path / "empty.jsonl")
    assert worker.require_approval is False
    claimed = queue_claim(worker)
    assert worker.process_job(claimed).status == "SUBMITTED"
    job.refresh_from_db()
    assert provider.applied == [job.id]


@pytest.mark.django_db
def test_worker_blocks_unapproved_when_required(tmp_path):
    _job()
    worker = ApplicationWorker(
        {"fake": FakeApplicationProvider()}, idempotency=IdempotencyStore(db_path=tmp_path / "idem.db"),
        approval_ledger=tmp_path / "empty.jsonl", require_approval=True,
    )
    assert "approval" in worker.process_job(queue_claim(worker)).note
