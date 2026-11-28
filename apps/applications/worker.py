"""Application worker with per-job isolation and fail-closed transitions.

This worker never discovers jobs. It processes only jobs claimed by the
existing queue and preserves the revalidation and idempotency gates.

Per-job approval (``data/review_approvals.jsonl``) is optional since
2026-11-29: the operator removed it from the submission policy. It is
enforced only when ``applications.require_per_job_approval`` is true in
``config/automation.yaml`` or ``require_approval=True`` is passed.
"""

from __future__ import annotations

import logging
import socket
import uuid
from pathlib import Path

from apps.core.config import settings
from apps.discovery import queue
from apps.discovery.models import DiscoveredJob
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.state_machine import ApplicationState
from apps.applications.providers.base import (
    ApplicationOutcome,
    ApplicationUnknownOutcome,
)
from apps.applications.readiness import is_approved

logger = logging.getLogger(__name__)


def approval_required_by_config() -> bool:
    """``applications.require_per_job_approval`` (default False)."""
    try:
        import yaml

        raw = yaml.safe_load(Path("config/automation.yaml").read_text(encoding="utf-8")) or {}
        return bool((raw.get("applications") or {}).get("require_per_job_approval", False))
    except Exception:
        return False


def build_worker_id() -> str:
    return f"worker-{socket.gethostname()}-{uuid.uuid4().hex[:6]}"


class ApplicationWorker:
    def __init__(
        self,
        providers: dict,
        *,
        idempotency: IdempotencyStore | None = None,
        worker_id: str | None = None,
        approval_ledger: Path | None = None,
        require_approval: bool | None = None,
    ) -> None:
        self.providers = providers
        self.idempotency = idempotency or IdempotencyStore()
        self.worker_id = worker_id or build_worker_id()
        # Production may use the default ledger. Tests MUST inject a temporary
        # ledger explicitly; see the worker tests and test fixtures.
        self.approval_ledger = approval_ledger
        self.require_approval = (
            approval_required_by_config() if require_approval is None else bool(require_approval)
        )

    @staticmethod
    def _safe_set_status(job_id: int, status: str) -> None:
        try:
            queue.set_status(job_id, status)
        except Exception:
            # A status-write failure must be visible, never silently swallowed.
            logger.exception("Could not set job %s status to %s", job_id, status)

    def _mark_unknown(self, job: DiscoveredJob, note: str) -> ApplicationOutcome:
        """Record an uncertain outcome so it cannot be automatically resubmitted."""
        try:
            self.idempotency.mark_unknown(
                job.provider, str(job.id), settings.applicant_id
            )
        except Exception:
            logger.exception("Could not mark idempotency state unknown for job %s", job.id)

        try:
            DiscoveredJob.objects.filter(pk=job.id).update(submission_unknown=True)
        except Exception:
            logger.exception("Could not persist unknown-submission flag for job %s", job.id)

        self._safe_set_status(job.id, ApplicationState.UNKNOWN_SUBMISSION_STATE.value)
        return ApplicationOutcome(
            status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
            note=note,
        )

    def _requires_human(self, job: DiscoveredJob, note: str) -> ApplicationOutcome:
        self._safe_set_status(job.id, ApplicationState.REQUIRES_HUMAN.value)
        return ApplicationOutcome(
            status=ApplicationState.REQUIRES_HUMAN.value,
            note=note,
        )

    def process_job(self, job: DiscoveredJob) -> ApplicationOutcome | None:
        """Process one claimed job without allowing its failure to abort a batch.

        Revalidation happens before submission-started is recorded. Once the
        provider's apply method is entered, any unexpected exception is treated
        as an unknown outcome because a remote side effect may already have
        occurred. This is deliberately conservative to prevent duplicates.
        """
        apply_started = False
        try:
            try:
                already_submitted = self.idempotency.already_submitted(
                    job.provider, str(job.id), settings.applicant_id
                )
            except Exception:
                logger.exception("Idempotency lookup failed for job %s", job.id)
                return self._requires_human(
                    job, "Cannot verify submission history; manual review required."
                )

            if already_submitted:
                self._safe_set_status(job.id, ApplicationState.SUBMITTED.value)
                return ApplicationOutcome(status="SUBMITTED", note="already verified")

            provider = self.providers.get(job.provider)
            if provider is None:
                self._safe_set_status(job.id, ApplicationState.FAILED.value)
                return ApplicationOutcome(
                    status=ApplicationState.FAILED.value,
                    note=f"No application provider registered for {job.provider!r}.",
                )

            # Approval lookup failures fail closed. Do not continue on an
            # unreadable or malformed approval ledger.
            try:
                approved = (not self.require_approval) or is_approved(job.id, self.approval_ledger)
            except Exception:
                logger.exception("Approval verification failed for job %s", job.id)
                self._safe_set_status(
                    job.id, ApplicationState.AWAITING_HUMAN_REVIEW.value
                )
                return ApplicationOutcome(
                    status=ApplicationState.AWAITING_HUMAN_REVIEW.value,
                    note="Approval could not be verified; no submission attempted.",
                )

            if not approved:
                self._safe_set_status(
                    job.id, ApplicationState.AWAITING_HUMAN_REVIEW.value
                )
                return ApplicationOutcome(
                    status=ApplicationState.AWAITING_HUMAN_REVIEW.value,
                    note="Submission blocked: explicit per-job approval required.",
                )

            # Revalidate while no submission has begun. Any exception requires
            # review and must not create a submission-started idempotency record.
            try:
                revalidation = provider.revalidate(job)
            except Exception:
                logger.exception("Revalidation failed for job %s", job.id)
                return self._requires_human(
                    job, "Revalidation failed; no application call was made."
                )

            if revalidation == "expired":
                self._safe_set_status(job.id, ApplicationState.EXPIRED.value)
                return ApplicationOutcome(status=ApplicationState.EXPIRED.value)

            if revalidation in ("auth_required", "challenge", "changed", "unknown"):
                return self._requires_human(
                    job, f"Revalidation returned {revalidation!r}; manual review required."
                )

            # Record intent only after revalidation. If recording the intent
            # fails, do not invoke the external application provider.
            try:
                self.idempotency.record_submission_started(
                    job.provider, str(job.id), settings.applicant_id
                )
            except Exception:
                logger.exception("Could not record submission start for job %s", job.id)
                return self._requires_human(
                    job, "Could not establish idempotency state; no application call made."
                )

            apply_started = True
            try:
                outcome = provider.apply(job)
            except ApplicationUnknownOutcome as exc:
                logger.warning("Unknown application outcome for job %s: %s", job.id, exc)
                return self._mark_unknown(
                    job, "Provider reported an unknown outcome; automatic retry forbidden."
                )
            except Exception as exc:
                # Once apply() begins, a generic exception may have happened
                # after the remote service accepted the application.
                logger.exception("Unexpected apply failure for job %s", job.id)
                return self._mark_unknown(
                    job,
                    f"Apply raised {type(exc).__name__}; remote outcome cannot be proven.",
                )

            if outcome.status == "SUBMITTED":
                if not outcome.verified:
                    return self._mark_unknown(
                        job, "Provider reported submission without reliable verification."
                    )
                try:
                    self.idempotency.mark_submitted(
                        job.provider, str(job.id), settings.applicant_id
                    )
                except Exception:
                    logger.exception("Verified submission could not be recorded for job %s", job.id)
                    return self._mark_unknown(
                        job, "Submission appeared verified but durable idempotency update failed."
                    )
                self._safe_set_status(job.id, ApplicationState.SUBMITTED.value)
                return outcome

            # A non-SUBMITTED result is safe to record as returned by the
            # provider; unknown values remain visible for investigation.
            self._safe_set_status(job.id, outcome.status)
            return outcome

        except Exception as exc:
            # Final per-job guard. Do not let one malformed job interrupt the
            # remaining claimed jobs. Once apply started, fail closed to UNKNOWN.
            logger.exception("Unhandled worker error for job %s", getattr(job, "id", "unknown"))
            if apply_started:
                return self._mark_unknown(
                    job, f"Unhandled {type(exc).__name__} after application execution began."
                )
            return self._requires_human(
                job, f"Unhandled {type(exc).__name__} before application execution; manual review required."
            )

    def run_once(self, *, limit: int = 1) -> int:
        claimed = queue.claim_next(self.worker_id, limit=max(0, limit))
        for job in claimed:
            try:
                self.process_job(job)
            except Exception:
                # Defensive isolation even if process_job is changed later.
                logger.exception("Unhandled per-job failure escaped for job %s", job.id)
                self._safe_set_status(job.id, ApplicationState.REQUIRES_HUMAN.value)
        return len(claimed)
