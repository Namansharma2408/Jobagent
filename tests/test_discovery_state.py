"""State-transition safety: monotonic discovery, no demotion, no clobbering."""

from __future__ import annotations

import pytest

from apps.discovery import queue as discovery_queue
from apps.discovery.ats import worker as ats_worker
from apps.discovery.ats.types import ATSCompany, ATSMetrics
from apps.discovery.filtering import FilterConfig
from apps.discovery.models import DiscoveredJob, DiscoveryRun
from apps.discovery.sources.engine import validate_report
from apps.discovery.sources.search import SearchRequest
from apps.discovery.scoring import score_job
from apps.pacing.state_machine import ApplicationState

from test_discovery_engine import _StubProvider, _add, _engine_with, _job


def _company() -> ATSCompany:
    return ATSCompany(
        name="Acme",
        ats_provider="stub",
        ats_identifier="board",
        careers_url="",
        enabled=True,
    )


def _metrics() -> ATSMetrics:
    return ATSMetrics(provider="stub")


@pytest.mark.django_db
def test_queued_job_never_demoted_on_rescore_miss():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10)
    engine.execute(SearchRequest(query="software"))
    job = DiscoveredJob.objects.get()
    assert job.status == ApplicationState.QUEUED.value
    # Rediscover with an unreachable threshold: score refreshes, status stays.
    engine2 = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10 ** 9)
    run, report = engine2.execute(SearchRequest(query="software"))
    validate_report(run, report)
    job.refresh_from_db()
    assert job.status == ApplicationState.QUEUED.value


@pytest.mark.django_db
def test_filtered_job_promotes_when_it_starts_passing():
    _add("Board", "board")
    engine = _engine_with(
        _StubProvider(jobs=[_job(ext="1", title="Office Manager")]), threshold=10
    )
    engine.execute(SearchRequest(query="manager"))
    job = DiscoveredJob.objects.get()
    assert job.status == ApplicationState.QUEUED.value
    DiscoveredJob.objects.filter(pk=job.pk).update(
        status=ApplicationState.FILTERED.value
    )
    engine2 = _engine_with(
        _StubProvider(jobs=[_job(ext="1", title="Office Manager")]), threshold=10
    )
    engine2.execute(SearchRequest(query="manager"))
    job.refresh_from_db()
    assert job.status == ApplicationState.QUEUED.value


@pytest.mark.django_db
def test_concurrent_claim_wins_over_discovery_score_write():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10)
    engine.execute(SearchRequest(query="software"))
    job = DiscoveredJob.objects.get()
    assert job.status == ApplicationState.QUEUED.value
    # Application worker claims the job after discovery loaded it...
    claimed = discovery_queue.claim_next("worker-1")
    assert [j.pk for j in claimed] == [job.pk]
    # ...then discovery's score write runs with a stale in-memory status
    # (QUEUED) while the row is PREPARING: the conditional update must not
    # clobber the claim.
    stale = DiscoveredJob.objects.get(pk=job.pk)
    DiscoveredJob.objects.filter(pk=job.pk).update(
        status=ApplicationState.PREPARING.value
    )
    stale.status = ApplicationState.QUEUED.value  # stale read
    ats_worker._apply_filter_and_score(
        stale,
        _job(ext="1"),
        keywords=("software",),
        filter_config=FilterConfig(),
        threshold=10,
        metrics=_metrics(),
        run=None,
    )
    live = DiscoveredJob.objects.get(pk=job.pk)
    assert live.status == ApplicationState.PREPARING.value
    assert live.claimed_by == "worker-1"


@pytest.mark.django_db
def test_unchanged_content_only_touches_last_seen():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10)
    engine.execute(SearchRequest(query="software"))
    job = DiscoveredJob.objects.get()
    first_seen, last_seen = job.first_seen_at, job.last_seen_at
    DiscoveredJob.objects.filter(pk=job.pk).update(score=33.0)
    engine2 = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10)
    engine2.execute(SearchRequest(query="software"))
    job.refresh_from_db()
    assert job.first_seen_at == first_seen
    assert job.last_seen_at >= last_seen
    # Score is not application state: rediscovery refreshes it deterministically.
    assert job.score == score_job(
        _job(ext="1"), keywords=("software",), threshold=10
    ).total
    assert job.status == ApplicationState.QUEUED.value
    assert DiscoveredJob.objects.count() == 1


@pytest.mark.django_db
def test_changed_content_refreshes_mutable_fields_only():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10)
    engine.execute(SearchRequest(query="software"))
    job = DiscoveredJob.objects.get()
    job.status = ApplicationState.SUBMITTED.value
    job.save()
    engine2 = _engine_with(
        _StubProvider(jobs=[_job(ext="1", title="Senior Software Engineer")]),
        threshold=10,
    )
    engine2.execute(SearchRequest(query="software"))
    job.refresh_from_db()
    assert job.title == "Senior Software Engineer"
    assert job.status == ApplicationState.SUBMITTED.value
    assert DiscoveredJob.objects.count() == 1


@pytest.mark.django_db
def test_discovery_run_records_ready_only_for_queued():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]), threshold=10)
    run, report = engine.execute(SearchRequest(query="software"))
    validate_report(run, report)
    assert run.ready == 1
    assert run.unique_jobs == 1
    assert DiscoveryRun.objects.get(run_id=run.run_id).ready == 1
