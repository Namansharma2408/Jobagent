"""Application dry-run: claim, scan, fill, validate — never submit."""

from __future__ import annotations

from contextlib import contextmanager

import pytest

from apps.applications.management.commands.application_dry_run import (
    run_application_dry_run,
)
from apps.applications.worker import ApplicationWorker, build_worker_id
from apps.applications.providers.base import ApplicationOutcome
from apps.discovery import queue as discovery_queue
from apps.discovery.models import DiscoveredJob
from apps.forms.models import FieldKind, FormField, FormSnapshot
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.state_machine import ApplicationState
from apps.applications.readiness import approve


def _queued_job(**over):
    params = dict(
        provider="stub",
        external_job_id="dry1",
        canonical_url="https://jobs.example.com/stub/dry1",
        title="Software Engineer",
        company="Acme",
        application_url="https://jobs.example.com/stub/dry1/apply",
        status=ApplicationState.QUEUED.value,
        score=80.0,
    )
    params.update(over)
    return DiscoveredJob.objects.create(**params)


class _FakePage:
    url = "https://jobs.example.com/stub/dry1/apply"

    def __init__(self):
        self.visited = []

    def goto(self, url, **kwargs):
        self.visited.append(url)


class _FakeEngine:
    def __init__(self, snapshot):
        self._snapshot = snapshot
        self.calls = 0

    def process(self, page):
        self.calls += 1
        unresolved = [f for f in self._snapshot.fields if f.required
                      and not f.value]
        filled = sum(1 for f in self._snapshot.fields if f.value)
        return type("EngineResult", (), {})() if False else _Result(
            self._snapshot, filled, unresolved
        )


class _Result:
    def __init__(self, snapshot, filled, unresolved):
        from apps.forms.dynamic import FormRunResult

        self.result = FormRunResult(
            snapshot=snapshot, filled=filled, unresolved=unresolved,
            passes=1, stopped_reason="stable",
        )


def _fields():
    return [
        FormField(
            field_id="full_name", question="What is your full name?",
            canonical="full_name", kind=FieldKind.TEXT, required=True,
            value="Jane Doe",
        ),
        FormField(
            field_id="work_auth", question="Are you authorized to work?",
            canonical="work_auth", kind=FieldKind.SELECT, required=True,
            value="",
        ),
    ]


def _run(job, snapshot):
    page = _FakePage()

    @contextmanager
    def pages():
        yield page

    engine = _FakeEngine(snapshot)
    report = run_application_dry_run(
        job,
        profile={},
        page_factory=pages,
        engine_factory=lambda: engine,
        state_before=ApplicationState.QUEUED.value,
    )
    return report, page, engine


@pytest.mark.django_db
def test_dry_run_reports_without_submitting_and_releases_claim():
    job = _queued_job()
    claimed = discovery_queue.claim_specific(job.pk, "worker-dry")
    assert claimed is not None
    report, page, engine = _run(
        claimed, FormSnapshot(fields=_fields(), signature="s", timestamp=0.0)
    )
    assert engine.calls == 1
    assert page.visited == ["https://jobs.example.com/stub/dry1/apply"]
    assert report.submitted is False
    assert report.form_detected is True
    assert report.fields_detected == 2
    assert report.fields_filled == 1
    assert report.unresolved_required == 1
    assert report.validation_passed is False
    assert report.state_before == ApplicationState.QUEUED.value
    # No secrets or values leak into the rendered report.
    rendered = report.render()
    assert "Jane Doe" not in rendered
    assert "cookie" not in rendered.lower()
    assert "APPLICATION" in rendered and "ANSWERS" in rendered
    # Claim still held by us (caller/command releases it afterwards).
    live = DiscoveredJob.objects.get(pk=job.pk)
    assert live.claimed_by == "worker-dry"
    assert discovery_queue.release(
        job.pk, status=ApplicationState.QUEUED.value,
        claimed_by="worker-dry",
    ) is True


@pytest.mark.django_db
def test_dry_run_uses_application_url_fallback_and_passes_when_resolved():
    job = _queued_job(application_url="")
    claimed = discovery_queue.claim_specific(job.pk, "worker-dry")
    fields = _fields()
    fields[1].value = "Yes"
    report, page, _ = _run(
        claimed, FormSnapshot(fields=fields, signature="s", timestamp=0.0)
    )
    assert page.visited == ["https://jobs.example.com/stub/dry1"]
    assert report.validation_passed is True
    assert report.unresolved_required == 0


@pytest.mark.django_db
def test_dry_run_path_contains_no_submit_capability():
    import pathlib

    src = pathlib.Path(
        "apps/applications/management/commands/application_dry_run.py"
    ).read_text()
    assert "auto_submit=" not in src  # no submit flag can ever be enabled
    assert ".click(" not in src  # the dry-run path clicks nothing
    assert "submitted=False" in src


class _FakeProvider:
    def __init__(self, outcome=None, error=None):
        self._outcome = outcome
        self._error = error
        self.applies = 0

    def revalidate(self, job):
        return "valid"

    def apply(self, job):
        self.applies += 1
        if self._error is not None:
            raise self._error
        return self._outcome


def _worker_job(**over):
    params = dict(
        provider="fake",
        external_job_id="w1",
        canonical_url="https://jobs.example.com/fake/w1",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.QUEUED.value,
        score=90.0,
    )
    params.update(over)
    return DiscoveredJob.objects.create(**params)


@pytest.mark.django_db
def test_worker_idempotency_prevents_second_submission(tmp_path):
    store = IdempotencyStore(db_path=str(tmp_path / "idem.db"))
    job = _worker_job()
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": _FakeProvider(
            outcome=ApplicationOutcome(status="SUBMITTED", verified=True))},
        idempotency=store,
        worker_id=build_worker_id(),
        approval_ledger=ledger,
    )
    claimed = discovery_queue.claim_next(worker.worker_id)
    assert len(claimed) == 1
    approve(claimed[0].id, "test", ledger)
    worker.process_job(claimed[0])
    assert DiscoveredJob.objects.get(pk=job.pk).status == (
        ApplicationState.SUBMITTED.value
    )
    # Second run: already submitted -> never calls apply again.
    provider2 = _FakeProvider(
        outcome=ApplicationOutcome(status="SUBMITTED", verified=True))
    worker2 = ApplicationWorker(
        {"fake": provider2}, idempotency=store,
        worker_id=build_worker_id(),
        approval_ledger=ledger,
    )
    DiscoveredJob.objects.filter(pk=job.pk).update(
        status=ApplicationState.QUEUED.value
    )
    claimed2 = discovery_queue.claim_next(worker2.worker_id)
    # already approved in first run; re-approval not needed for idempotency check
    worker2.process_job(claimed2[0])
    assert provider2.applies == 0
    assert DiscoveredJob.objects.get(pk=job.pk).status == (
        ApplicationState.SUBMITTED.value
    )


@pytest.mark.django_db
def test_worker_ambiguous_outcome_becomes_unknown_and_vetoes_reclaim(tmp_path):
    from apps.applications.providers.base import ApplicationUnknownOutcome

    store = IdempotencyStore(db_path=str(tmp_path / "idem.db"))
    job = _worker_job(external_job_id="w2",
                      canonical_url="https://jobs.example.com/fake/w2")
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": _FakeProvider(error=ApplicationUnknownOutcome("lost"))},
        idempotency=store,
        worker_id=build_worker_id(),
        approval_ledger=ledger,
    )
    claimed = discovery_queue.claim_next(worker.worker_id)
    approve(claimed[0].id, "test", ledger)
    outcome = worker.process_job(claimed[0])
    assert outcome.status == "UNKNOWN_SUBMISSION_STATE"
    live = DiscoveredJob.objects.get(pk=job.pk)
    assert live.status == ApplicationState.UNKNOWN_SUBMISSION_STATE.value
    assert live.submission_unknown is True
    # Never reclaimable, never resubmitted.
    assert discovery_queue.claim_next("another-worker") == []
    assert discovery_queue.recover_expired_claims() == 0


@pytest.mark.django_db
def test_worker_unverified_success_demoted_to_unknown(tmp_path):
    store = IdempotencyStore(db_path=str(tmp_path / "idem.db"))
    job = _worker_job(external_job_id="w3",
                      canonical_url="https://jobs.example.com/fake/w3")
    ledger = tmp_path / "approvals.jsonl"
    worker = ApplicationWorker(
        {"fake": _FakeProvider(
            outcome=ApplicationOutcome(status="SUBMITTED", verified=False))},
        idempotency=store,
        worker_id=build_worker_id(),
        approval_ledger=ledger,
    )
    claimed = discovery_queue.claim_next(worker.worker_id)
    approve(claimed[0].id, "test", ledger)
    outcome = worker.process_job(claimed[0])
    assert outcome.status == "UNKNOWN_SUBMISSION_STATE"
    assert DiscoveredJob.objects.get(pk=job.pk).status == (
        ApplicationState.UNKNOWN_SUBMISSION_STATE.value
    )
