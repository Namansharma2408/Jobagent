import threading
from datetime import datetime, timedelta, timezone

import pytest

from apps.discovery import queue
from apps.discovery.models import DiscoveredJob
from apps.pacing.state_machine import ApplicationState


def _make_job(status=ApplicationState.QUEUED.value, score=90):
    return DiscoveredJob.objects.create(
        provider="fake",
        canonical_url=f"https://x/{datetime.now().timestamp()}{id(object())}",
        title="t",
        company="c",
        score=score,
        status=status,
    )


@pytest.mark.django_db(transaction=True)
def test_concurrent_claim_only_one_winner():
    job = _make_job()
    results = []

    def worker(wid):
        from django.db import close_old_connections

        close_old_connections()
        results.append((wid, len(queue.claim_next(wid))))

    threads = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    total = sum(n for _, n in results)
    assert total == 1
    job.refresh_from_db()
    assert job.status == ApplicationState.PREPARING.value
    assert job.claimed_by is not None


@pytest.mark.django_db
def test_claim_lease_expiry_recovers_job():
    job = _make_job()
    claimed = queue.claim_next("w1", lease_seconds=60)
    assert len(claimed) == 1
    DiscoveredJob.objects.filter(pk=job.pk).update(
        claim_expires_at=datetime.now(timezone.utc) - timedelta(seconds=5)
    )
    recovered = queue.recover_expired_claims()
    assert recovered == 1
    job.refresh_from_db()
    assert job.status == ApplicationState.QUEUED.value
    assert job.claimed_by is None


@pytest.mark.django_db
def test_unknown_submission_never_reclaimed():
    job = _make_job(status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value)
    claimed = queue.claim_next("w1")
    assert claimed == []
    # even if a stale PREPARING row survives a crash, recovery must not
    # resurrect a job flagged with an unknown submission state.
    DiscoveredJob.objects.filter(pk=job.pk).update(
        status=ApplicationState.PREPARING.value,
        submission_unknown=True,
        claim_expires_at=datetime.now(timezone.utc) - timedelta(seconds=5),
    )
    recovered = queue.recover_expired_claims()
    assert recovered == 0
    job.refresh_from_db()
    assert job.status != ApplicationState.QUEUED.value


@pytest.mark.django_db
def test_mark_ready_respects_threshold():
    job = _make_job(status=ApplicationState.DISCOVERED.value, score=40)
    assert queue.mark_ready(job, threshold=75) is False
    job.score = 80
    job.save()
    assert queue.mark_ready(job, threshold=75) is True
    job.refresh_from_db()
    assert job.status == ApplicationState.QUEUED.value
