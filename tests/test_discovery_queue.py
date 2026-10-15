"""Durable queue: targeted claims, leases, recovery, backpressure, staleness."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.discovery import queue as discovery_queue
from apps.discovery.ats import worker as ats_worker
from apps.discovery.models import DiscoveredJob
from apps.discovery.sources.engine import validate_report
from apps.discovery.sources.search import SearchRequest
from apps.pacing.state_machine import ApplicationState

from test_discovery_engine import _StubProvider, _add, _engine_with, _job


def _queued_job(**over):
    params = dict(
        provider="stub",
        external_job_id="q1",
        canonical_url="https://jobs.example.com/stub/q1",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.QUEUED.value,
        score=80.0,
    )
    params.update(over)
    return DiscoveredJob.objects.create(**params)


@pytest.mark.django_db
def test_claim_specific_targets_one_job():
    first = _queued_job(external_job_id="q1",
                        canonical_url="https://jobs.example.com/stub/q1")
    _queued_job(external_job_id="q2",
                canonical_url="https://jobs.example.com/stub/q2")
    claimed = discovery_queue.claim_specific(first.pk, "worker-a")
    assert claimed is not None
    assert claimed.pk == first.pk
    assert claimed.status == ApplicationState.PREPARING.value
    assert claimed.claimed_by == "worker-a"
    # Second worker cannot take the same job.
    assert discovery_queue.claim_specific(first.pk, "worker-b") is None
    live = DiscoveredJob.objects.get(pk=first.pk)
    assert live.claimed_by == "worker-a"


@pytest.mark.django_db
def test_claim_specific_refuses_non_queued_and_ambiguous():
    job = _queued_job()
    DiscoveredJob.objects.filter(pk=job.pk).update(
        status=ApplicationState.SUBMITTED.value
    )
    assert discovery_queue.claim_specific(job.pk, "worker-a") is None
    DiscoveredJob.objects.filter(pk=job.pk).update(
        status=ApplicationState.QUEUED.value, submission_unknown=True
    )
    assert discovery_queue.claim_specific(job.pk, "worker-a") is None


@pytest.mark.django_db
def test_renew_lease_only_by_owner():
    job = _queued_job()
    claimed = discovery_queue.claim_next("worker-a")
    assert len(claimed) == 1
    first_expiry = DiscoveredJob.objects.get(pk=job.pk).claim_expires_at
    assert discovery_queue.renew_lease(job.pk, "worker-b") is False
    assert discovery_queue.renew_lease(
        job.pk, "worker-a", lease_seconds=3600
    ) is True
    renewed = DiscoveredJob.objects.get(pk=job.pk).claim_expires_at
    assert renewed > first_expiry


@pytest.mark.django_db
def test_release_guarded_by_claim_owner():
    job = _queued_job()
    discovery_queue.claim_next("worker-a")
    assert discovery_queue.release(
        job.pk, status=ApplicationState.QUEUED.value, claimed_by="worker-b"
    ) is False
    live = DiscoveredJob.objects.get(pk=job.pk)
    assert live.status == ApplicationState.PREPARING.value
    assert discovery_queue.release(
        job.pk, status=ApplicationState.QUEUED.value, claimed_by="worker-a"
    ) is True
    live.refresh_from_db()
    assert live.status == ApplicationState.QUEUED.value
    assert live.claimed_by is None


@pytest.mark.django_db
def test_worker_crash_recovery_and_unknown_veto():
    job = _queued_job()
    ambiguous = _queued_job(external_job_id="q9",
                            canonical_url="https://jobs.example.com/stub/q9")
    discovery_queue.claim_next("worker-a")
    # Vet ambiguous jobs out of the claim path entirely.
    DiscoveredJob.objects.filter(pk=ambiguous.pk).update(
        status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
        submission_unknown=True,
    )
    past = timezone.now() - timedelta(seconds=5)
    DiscoveredJob.objects.filter(
        status=ApplicationState.PREPARING.value
    ).update(claim_expires_at=past)
    recovered = discovery_queue.recover_expired_claims()
    assert recovered == 1
    job.refresh_from_db()
    assert job.status == ApplicationState.QUEUED.value
    assert job.claimed_by is None
    ambiguous.refresh_from_db()
    assert ambiguous.status == ApplicationState.UNKNOWN_SUBMISSION_STATE.value
    # Another worker can now safely take the recovered job.
    retaken = discovery_queue.claim_next("worker-b")
    assert [j.pk for j in retaken] == [job.pk]


@pytest.mark.django_db
def test_backpressure_holds_queue_entry_but_persists(monkeypatch):
    from types import SimpleNamespace

    import apps.discovery.sources.engine as engine_module

    _queued_job()  # saturate: depth(1) >= max_queued(1)
    monkeypatch.setattr(
        engine_module,
        "settings",
        SimpleNamespace(
            ready_score_threshold=10, max_queued=1, stale_job_hours=168
        ),
    )
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="new")]), threshold=10)
    run, report = engine.execute(SearchRequest(query="software"))
    validate_report(run, report)
    held = DiscoveredJob.objects.get(external_job_id="new")
    assert held.status == ApplicationState.DISCOVERED.value
    assert run.ready == 0
    assert sum(o.get("backpressure_holds", 0)
               for o in report["sources"]) == 1


@pytest.mark.django_db
def test_mark_stale_jobs_flags_posting_not_application_state():
    old = timezone.now() - timedelta(days=10)
    job = DiscoveredJob.objects.create(
        provider="stub",
        external_job_id="old",
        canonical_url="https://jobs.example.com/stub/old",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.SUBMITTED.value,
        source_metadata={"ats_identifier": "board"},
    )
    DiscoveredJob.objects.filter(pk=job.pk).update(last_seen_at=old)
    count = ats_worker.mark_stale_jobs(
        provider="stub", identifier="board", seen_ids=set(), grace_hours=24,
    )
    assert count == 1
    job.refresh_from_db()
    assert job.source_metadata["source_status"] == "stale"
    assert job.status == ApplicationState.SUBMITTED.value
    # Second pass does not re-flag; seen ids are excluded.
    assert ats_worker.mark_stale_jobs(
        provider="stub", identifier="board", seen_ids={job.pk},
        grace_hours=24,
    ) == 0


@pytest.mark.django_db
def test_queue_depth_counts_queued_only():
    _queued_job()
    _queued_job(external_job_id="d2",
                canonical_url="https://jobs.example.com/stub/d2",
                status=ApplicationState.DISCOVERED.value)
    assert discovery_queue.queue_depth() == 1
