"""Application worker.

Claims READY_TO_APPLY jobs from the queue and drives an
ApplicationProvider. Never performs discovery searches. Idempotent:
already-submitted or unknown-submission jobs are never resubmitted.
"""

from __future__ import annotations

import logging
import socket
import uuid

from apps.core.config import settings
from apps.discovery.models import DiscoveredJob
from apps.discovery import queue
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.state_machine import ApplicationState
from apps.applications.providers.base import (
    ApplicationOutcome,
    ApplicationUnknownOutcome,
)

logger = logging.getLogger(__name__)


def build_worker_id() -> str:
    return f"worker-{socket.gethostname()}-{uuid.uuid4().hex[:6]}"


class ApplicationWorker:
    def __init__(
        self,
        providers: dict,
        *,
        idempotency: IdempotencyStore | None = None,
        worker_id: str | None = None,
    ) -> None:
        self.providers = providers
        self.idempotency = idempotency or IdempotencyStore()
        self.worker_id = worker_id or build_worker_id()

    def process_job(self, job: DiscoveredJob) -> ApplicationOutcome | None:
        if self.idempotency.already_submitted(
            job.provider, str(job.id), settings.applicant_id
        ):
            queue.set_status(job.id, ApplicationState.SUBMITTED.value)
            return ApplicationOutcome(status="SUBMITTED", note="already")

        provider = self.providers.get(job.provider)
        if provider is None:
            queue.set_status(job.id, ApplicationState.FAILED.value)
            return None

        self.idempotency.record_submission_started(
            job.provider, str(job.id), settings.applicant_id
        )

        revalidation = provider.revalidate(job)
        if revalidation == "expired":
            queue.set_status(job.id, ApplicationState.EXPIRED.value)
            return ApplicationOutcome(status="EXPIRED")
        if revalidation in ("auth_required", "challenge"):
            queue.set_status(job.id, ApplicationState.REQUIRES_HUMAN.value)
            return ApplicationOutcome(status="REQUIRES_HUMAN")
        if revalidation in ("changed", "unknown"):
            queue.set_status(job.id, ApplicationState.REQUIRES_HUMAN.value)
            return ApplicationOutcome(status="REQUIRES_HUMAN")

        try:
            outcome = provider.apply(job)
        except ApplicationUnknownOutcome:
            # Never resubmit: record unknown and stop.
            self.idempotency.mark_unknown(
                job.provider, str(job.id), settings.applicant_id
            )
            DiscoveredJob.objects.filter(pk=job.id).update(
                submission_unknown=True
            )
            queue.set_status(
                job.id, ApplicationState.UNKNOWN_SUBMISSION_STATE.value
            )
            return ApplicationOutcome(status="UNKNOWN_SUBMISSION_STATE")
        except Exception as exc:
            queue.set_status(job.id, ApplicationState.FAILED.value)
            logger.warning("application failed for %s: %s", job.id, exc)
            return ApplicationOutcome(status="FAILED", note=str(exc))

        if outcome.verified and outcome.status == "SUBMITTED":
            self.idempotency.mark_submitted(
                job.provider, str(job.id), settings.applicant_id
            )
            queue.set_status(job.id, ApplicationState.SUBMITTED.value)
            return outcome

        if outcome.status == "SUBMITTED":
            # Unverified success: treat as unknown.
            self.idempotency.mark_unknown(
                job.provider, str(job.id), settings.applicant_id
            )
            DiscoveredJob.objects.filter(pk=job.id).update(
                submission_unknown=True
            )
            queue.set_status(
                job.id, ApplicationState.UNKNOWN_SUBMISSION_STATE.value
            )
            return ApplicationOutcome(status="UNKNOWN_SUBMISSION_STATE")

        queue.set_status(job.id, outcome.status)
        return outcome

    def run_once(self, *, limit: int = 1) -> int:
        claimed = queue.claim_next(self.worker_id, limit=limit)
        for job in claimed:
            self.process_job(job)
        return len(claimed)
