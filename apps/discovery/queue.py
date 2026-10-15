"""SQLite-safe atomic claiming of ready jobs.

Claim lease: jobs stuck in PREPARING with an expired claim return to
QUEUED, except jobs whose submission state is unknown — those stay in
UNKNOWN_SUBMISSION_STATE and are never auto-resubmitted because the
status machine does not transition them back to QUEUED.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from django.db import OperationalError, models, transaction

from apps.discovery.models import DiscoveredJob
from apps.pacing.state_machine import ApplicationState


def _now() -> datetime:
    return datetime.now(timezone.utc)


def mark_ready(job: DiscoveredJob, threshold: float | None = None) -> bool:
    """Move a discovered job into QUEUED when it passes the score gate."""
    from apps.core.config import settings

    if threshold is None:
        threshold = float(settings.ready_score_threshold)
    if job.score < threshold:
        return False
    if job.status != ApplicationState.DISCOVERED.value:
        return False
    updated = DiscoveredJob.objects.filter(
        pk=job.pk, status=ApplicationState.DISCOVERED.value
    ).update(status=ApplicationState.QUEUED.value)
    if updated:
        job.status = ApplicationState.QUEUED.value
        return True
    return False


def claim_next(
    worker_id: str,
    *,
    lease_seconds: int | None = None,
    limit: int = 1,
) -> list[DiscoveredJob]:
    from apps.core.config import settings

    if lease_seconds is None:
        lease_seconds = settings.claim_lease_seconds

    claimed: list[DiscoveredJob] = []
    now = _now()
    for _ in range(max(limit, 1)):
        job = _claim_one(worker_id, now, lease_seconds)
        if job is None:
            break
        claimed.append(job)
    return claimed


def _claim_one(worker_id: str, now, lease_seconds):
    for attempt in range(6):
        try:
            with transaction.atomic():
                candidate = (
                    DiscoveredJob.objects.filter(
                        models.Q(status=ApplicationState.QUEUED.value)
                        | models.Q(
                            status=ApplicationState.PREPARING.value,
                            claim_expires_at__lt=now,
                        )
                    )
                    .exclude(submission_unknown=True)
                    .order_by("-score", "first_seen_at")
                    .first()
                )
                if candidate is None:
                    return None
                updated = DiscoveredJob.objects.filter(
                    pk=candidate.pk,
                    status=candidate.status,
                ).update(
                    status=ApplicationState.PREPARING.value,
                    claimed_by=worker_id,
                    claimed_at=now,
                    claim_expires_at=now
                    + timedelta(seconds=lease_seconds),
                )
                if updated != 1:
                    continue  # lost the race; retry
                return DiscoveredJob.objects.get(pk=candidate.pk)
        except OperationalError as exc:
            if "locked" in str(exc) and attempt < 5:
                time.sleep(0.05 * (attempt + 1))
                continue
            raise
    return None


def claim_specific(
    job_id: int,
    worker_id: str,
    *,
    lease_seconds: int | None = None,
) -> DiscoveredJob | None:
    """Atomically claim one job by id (targeted dry-run / application).

    Only a QUEUED, non-ambiguous job can be claimed; anything else returns
    None and the row is untouched. Used when a specific job (not the
    highest-priority one) must be processed.
    """
    from apps.core.config import settings

    if lease_seconds is None:
        lease_seconds = settings.claim_lease_seconds
    now = _now()
    try:
        with transaction.atomic():
            updated = (
                DiscoveredJob.objects.filter(
                    pk=job_id,
                    status=ApplicationState.QUEUED.value,
                )
                .exclude(submission_unknown=True)
                .update(
                    status=ApplicationState.PREPARING.value,
                    claimed_by=worker_id,
                    claimed_at=now,
                    claim_expires_at=now
                    + timedelta(seconds=lease_seconds),
                )
            )
    except OperationalError:
        return None
    if updated != 1:
        return None
    return DiscoveredJob.objects.get(pk=job_id)


def renew_lease(
    job_id: int,
    worker_id: str,
    *,
    lease_seconds: int | None = None,
) -> bool:
    """Extend a held claim. Only the owning worker in PREPARING may renew."""
    from apps.core.config import settings

    if lease_seconds is None:
        lease_seconds = settings.claim_lease_seconds
    now = _now()
    updated = DiscoveredJob.objects.filter(
        pk=job_id,
        status=ApplicationState.PREPARING.value,
        claimed_by=worker_id,
    ).update(claim_expires_at=now + timedelta(seconds=lease_seconds))
    return updated == 1


def queue_depth(*, status: str | None = None) -> int:
    """Number of jobs waiting in ``status`` (default QUEUED)."""
    if status is None:
        status = ApplicationState.QUEUED.value
    return DiscoveredJob.objects.filter(status=status).count()


def release(
    job_id: int,
    *,
    status: str,
    reason: str = "",
    claimed_by: str | None = None,
) -> bool:
    """Release a claim back to ``status``. Returns True when applied.

    When ``claimed_by`` is given the release only applies if that worker
    still holds the claim — a stale worker can never release (or steal)
    another worker's job.
    """
    qs = DiscoveredJob.objects.filter(pk=job_id)
    if claimed_by is not None:
        qs = qs.filter(claimed_by=claimed_by)
    updated = qs.update(
        status=status,
        claimed_by=None,
        claimed_at=None,
        claim_expires_at=None,
    )
    return updated == 1


def recover_expired_claims(now: datetime | None = None) -> int:
    """Return expired PREPARING jobs to QUEUED when safe."""
    now = now or _now()
    stale = DiscoveredJob.objects.filter(
        status=ApplicationState.PREPARING.value,
        claim_expires_at__lt=now,
        submission_unknown=False,
    )
    return stale.update(
        status=ApplicationState.QUEUED.value,
        claimed_by=None,
        claimed_at=None,
        claim_expires_at=None,
    )


def set_status(job_id: int, status: str) -> None:
    DiscoveredJob.objects.filter(pk=job_id).update(status=status)
