
"""Approval-gated application submission for one QUEUED job.

Default mode is DRY-RUN. Submission requires:
- --submit
- explicit per-job approval, only when
  ``applications.require_per_job_approval`` is true (off since 2026-11-29)
- JOBAGENT_ALLOW_SUBMIT=1
- a passing readiness gate
- no previous or unknown submission
- a recognized, visible submit control
- explicit confirmation after the click

Unknown submission outcomes are never automatically retried.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from django.core.management.base import BaseCommand, CommandError

from apps.applications.worker import build_worker_id
from apps.applications.readiness import (
    ReadinessInput,
    readiness_gate,
    is_approved,
)
from apps.discovery import queue as discovery_queue
from apps.discovery.models import DiscoveredJob
from apps.forms.engine import FormEngine
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.state_machine import ApplicationState

logger = logging.getLogger(__name__)

PROFILE_PATH = Path("config/profile.json")


@dataclass
class SubmitReport:
    job_id: int
    state_before: str
    state_after: str
    ready: bool = False
    blockers: list[str] = field(default_factory=list)
    submitted: bool = False
    outcome: str = ""
    fields_filled: int = 0
    unresolved_required: int = 0


def _main_profile_page():
    """Use the configured application browser profile."""
    from apps.browser import manager

    return manager.application_page(headless=True)


def _applicant_key(profile: dict) -> str:
    """Use one stable applicant identifier for all idempotency operations."""
    return str(
        profile.get("applicant_id")
        or profile.get("email")
        or "default"
    ).strip().lower()


def _valid_http_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname)
    except (TypeError, ValueError):
        return False


def _same_host(expected_url: str, actual_url: str) -> bool:
    """Require the final page to remain on the application URL's host."""
    if not _valid_http_url(expected_url) or not _valid_http_url(actual_url):
        return False

    expected = (urlparse(expected_url).hostname or "").lower().rstrip(".")
    actual = (urlparse(actual_url).hostname or "").lower().rstrip(".")
    return bool(expected and actual and expected == actual)


def _required_fields(snapshot) -> list:
    return [item for item in snapshot.fields if item.required]


def _find_submit_button(page):
    """Find a visible submit control; never click an arbitrary first button."""
    # Deliberately avoid broad labels such as "Next" or "Continue".
    patterns = re.compile(
        r"^(submit application|submit|send application|finish application)$",
        re.IGNORECASE,
    )

    try:
        buttons = page.get_by_role("button", name=patterns)
        for index in range(buttons.count()):
            candidate = buttons.nth(index)
            if candidate.is_visible():
                return candidate
    except Exception:
        logger.debug("Accessible submit-button lookup failed", exc_info=True)

    try:
        candidates = page.locator(
            "button[type='submit'], input[type='submit']"
        )
        for index in range(candidates.count()):
            candidate = candidates.nth(index)
            if candidate.is_visible():
                return candidate
    except Exception:
        logger.debug("Submit input lookup failed", exc_info=True)

    return None


def _mark_unknown(job, worker_id, idem, applicant_key):
    """Persist an uncertain outcome and prevent automatic resubmission."""
    idem.mark_unknown(job.provider, str(job.pk), applicant_key)

    DiscoveredJob.objects.filter(pk=job.pk).update(
        submission_unknown=True
    )

    discovery_queue.release(
        job.pk,
        status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
        claimed_by=worker_id,
    )


class Command(BaseCommand):
    help = "Approval-gated application submit (dry-run by default)."

    def add_arguments(self, parser):
        parser.add_argument("--job-id", type=int, required=True)
        parser.add_argument(
            "--submit",
            action="store_true",
            help="Actually submit; requires the environment flag (and an approval when configured).",
        )
        parser.add_argument(
            "--knowledge-path",
            default="config/knowledge.json",
        )
        parser.add_argument("--max-passes", type=int, default=5)

    def handle(self, *args, **options):
        job_id = options["job_id"]

        try:
            job = DiscoveredJob.objects.get(pk=job_id)
        except DiscoveredJob.DoesNotExist as exc:
            raise CommandError(f"No job found with id={job_id}") from exc

        if job.status != ApplicationState.QUEUED.value:
            raise CommandError(
                f"Job {job.pk} is {job.status}; expected QUEUED."
            )

        if getattr(job, "submission_unknown", False):
            raise CommandError(
                "This job has an unknown submission outcome. "
                "Reconcile it manually before attempting another application."
            )

        worker_id = build_worker_id()
        claimed = discovery_queue.claim_specific(job.pk, worker_id)

        if claimed is None:
            raise CommandError(f"Could not claim job {job.pk}.")

        report = SubmitReport(
            job_id=job.pk,
            state_before=ApplicationState.QUEUED.value,
            state_after=ApplicationState.QUEUED.value,
        )

        submission_started = False
        claim_released = False

        try:
            try:
                profile = json.loads(
                    PROFILE_PATH.read_text(encoding="utf-8")
                )
            except FileNotFoundError as exc:
                raise CommandError(
                    f"Missing applicant profile: {PROFILE_PATH}"
                ) from exc
            except json.JSONDecodeError as exc:
                raise CommandError(
                    f"Invalid JSON in applicant profile: {PROFILE_PATH}"
                ) from exc

            applicant_key = _applicant_key(profile)
            target_url = job.application_url or job.canonical_url

            if not _valid_http_url(target_url):
                raise CommandError(
                    f"Invalid application URL for job {job.pk}: {target_url!r}"
                )

            idem = IdempotencyStore()

            # Check idempotency before opening or filling the application.
            if idem.already_submitted(
                job.provider, str(job.pk), applicant_key
            ):
                report.outcome = "already submitted"
                report.state_after = ApplicationState.SUBMITTED.value
                discovery_queue.release(
                    job.pk,
                    status=ApplicationState.SUBMITTED.value,
                    claimed_by=worker_id,
                )
                claim_released = True
                return self._print_report(report)

            with _main_profile_page() as page:
                page.goto(
                    target_url,
                    wait_until="domcontentloaded",
                    timeout=30_000,
                )

                if not _same_host(target_url, page.url or ""):
                    report.outcome = "blocked: application URL redirected to a different host"
                    report.blockers.append(
                        "Final page host does not match the application URL host."
                    )
                    return self._release_for_review(
                        job, worker_id, report, claim_released
                    )

                engine = FormEngine(
                    profile=profile,
                    knowledge_path=options["knowledge_path"],
                    max_passes=options["max_passes"],
                )
                outcome = engine.process(page)
                result = outcome.result
                snapshot = result.snapshot

                filled_ids = set(
                    getattr(result, "filled_ids", set()) or set()
                )
                unresolved = list(result.unresolved or [])
                unresolved_required = [
                    item for item in unresolved
                    if getattr(item, "required", False)
                ]

                required = _required_fields(snapshot)
                required_detected = len(required)

                # A field appearing in filled_ids is evidence of a fill
                # operation, not proof of server-side acceptance.
                required_filled = sum(
                    1 for item in required
                    if item.field_id in filled_ids
                )

                # Do not claim that a file was uploaded merely because
                # a file input was marked as filled. Actual upload
                # verification is not implemented in this command.
                required_file_fields = [
                    item for item in required
                    if getattr(item.kind, "value", item.kind) == "file"
                ]

                required_docs = (
                    ["resume"] if required_file_fields else []
                )
                docs_attached = []

                validation_errors = []
                if unresolved_required:
                    validation_errors.append("unresolved required fields")

                if required_file_fields:
                    validation_errors.append(
                        "required document upload is not independently verified"
                    )

                final_url = page.url or ""
                url_matches_job = _same_host(target_url, final_url)

                gate = readiness_gate(
                    ReadinessInput(
                        job_id=job.pk,
                        company=job.company,
                        title=job.title,
                        provider=job.provider,
                        application_url=target_url,
                        final_url=final_url,
                        applicant_id=applicant_key,
                        expected_applicant_id=applicant_key,
                        required_detected=required_detected,
                        required_answered=required_filled,
                        required_verified=required_filled,
                        required_unresolved=[
                            item.question for item in unresolved_required
                        ],
                        required_documents=required_docs,
                        documents_attached=docs_attached,
                        validation_errors=validation_errors,
                        already_submitted=False,
                        submission_unknown=bool(job.submission_unknown),
                        claim_owner_ok=True,
                        url_matches_job=url_matches_job,
                    )
                )

                report.ready = bool(gate.get("ready"))
                report.blockers = list(gate.get("blockers", []))
                report.fields_filled = int(
                    getattr(result, "filled", len(filled_ids)) or 0
                )
                report.unresolved_required = len(unresolved_required)

                if not report.ready:
                    report.outcome = "blocked: readiness gate failed"
                    return self._release_for_review(
                        job, worker_id, report, claim_released
                    )

                if not options["submit"]:
                    report.outcome = "ready (dry-run; no submit)"
                    return self._release_to_queue(
                        job, worker_id, report, claim_released
                    )

                from apps.applications.worker import approval_required_by_config

                if approval_required_by_config() and not is_approved(job.pk):
                    report.outcome = "blocked: not approved"
                    report.blockers.append(
                        "No explicit per-job approval found."
                    )
                    return self._release_for_review(
                        job, worker_id, report, claim_released
                    )

                if os.getenv("JOBAGENT_ALLOW_SUBMIT", "0").strip().lower() not in {
                    "1", "true", "yes"
                }:
                    report.outcome = "blocked: JOBAGENT_ALLOW_SUBMIT not set"
                    report.blockers.append(
                        "Set JOBAGENT_ALLOW_SUBMIT=1 to enable submission."
                    )
                    return self._release_to_queue(
                        job, worker_id, report, claim_released
                    )

                # Recheck immediately before attempting submission.
                if idem.already_submitted(
                    job.provider, str(job.pk), applicant_key
                ):
                    report.outcome = "already submitted"
                    report.state_after = ApplicationState.SUBMITTED.value
                    discovery_queue.release(
                        job.pk,
                        status=ApplicationState.SUBMITTED.value,
                        claimed_by=worker_id,
                    )
                    claim_released = True
                    return self._print_report(report)

                button = _find_submit_button(page)
                if button is None:
                    report.outcome = "blocked: no recognized submit control"
                    report.blockers.append(
                        "No visible, recognized submit control was found."
                    )
                    return self._release_for_review(
                        job, worker_id, report, claim_released
                    )

                # From this point onward, an interrupted operation must
                # be treated as potentially submitted.
                idem.record_submission_started(
                    job.provider, str(job.pk), applicant_key
                )
                submission_started = True

                try:
                    button.click(timeout=10_000)
                except Exception as exc:
                    logger.warning("Submit click raised an exception: %s", exc)
                    _mark_unknown(job, worker_id, idem, applicant_key)
                    claim_released = True
                    report.state_after = (
                        ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                    )
                    report.outcome = "submit click uncertain; manual reconciliation required"
                    return self._print_report(report)

                try:
                    page.wait_for_timeout(3_000)
                except Exception:
                    pass

                body_text = ""
                try:
                    body_text = page.inner_text("body") or ""
                except Exception:
                    logger.warning(
                        "Could not read confirmation page text.",
                        exc_info=True,
                    )

                final_url = page.url or ""

                from apps.external_applications.google_forms.submitter import (
                    is_confirmation_text,
                    is_confirmation_url,
                )

                confirmed = (
                    is_confirmation_text(body_text)
                    or is_confirmation_url(final_url)
                )

                if confirmed:
                    idem.mark_submitted(
                        job.provider, str(job.pk), applicant_key
                    )
                    discovery_queue.release(
                        job.pk,
                        status=ApplicationState.SUBMITTED.value,
                        claimed_by=worker_id,
                    )
                    claim_released = True
                    report.state_after = ApplicationState.SUBMITTED.value
                    report.submitted = True
                    report.outcome = "submitted (confirmation detected)"
                else:
                    _mark_unknown(job, worker_id, idem, applicant_key)
                    claim_released = True
                    report.state_after = (
                        ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                    )
                    report.outcome = "unknown submission outcome; manual reconciliation required"

        except CommandError:
            raise
        except Exception as exc:
            logger.exception("Application processing failed for job %s", job.pk)

            if submission_started:
                # Never send a second application after an uncertain click.
                try:
                    _mark_unknown(
                        job,
                        worker_id,
                        IdempotencyStore(),
                        _applicant_key(profile),
                    )
                    claim_released = True
                    report.state_after = (
                        ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                    )
                    report.outcome = "processing failed after submission started; outcome unknown"
                except Exception:
                    logger.exception(
                        "Could not persist unknown submission state."
                    )
            else:
                report.outcome = f"processing error: {exc}"
                report.blockers.append(str(exc))

        finally:
            # Prevent jobs from remaining stuck in PREPARING after errors.
            if not claim_released:
                try:
                    job.refresh_from_db()
                    if job.claimed_by == worker_id:
                        if submission_started:
                            discovery_queue.release(
                                job.pk,
                                status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
                                claimed_by=worker_id,
                            )
                            report.state_after = (
                                ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                            )
                        else:
                            discovery_queue.release(
                                job.pk,
                                status=ApplicationState.REQUIRES_HUMAN.value,
                                claimed_by=worker_id,
                            )
                            report.state_after = (
                                ApplicationState.REQUIRES_HUMAN.value
                            )
                except Exception:
                    logger.exception(
                        "Could not release claim for job %s", job.pk
                    )

        return self._print_report(report)

    def _release_for_review(
        self, job, worker_id, report, claim_released
    ):
        if not claim_released:
            target_status = (
                ApplicationState.AWAITING_HUMAN_REVIEW.value
                if report.unresolved_required
                else ApplicationState.REQUIRES_HUMAN.value
            )
            discovery_queue.release(
                job.pk,
                status=target_status,
                claimed_by=worker_id,
            )
            report.state_after = target_status
        return self._print_report(report)

    def _release_to_queue(
        self, job, worker_id, report, claim_released
    ):
        if not claim_released:
            discovery_queue.release(
                job.pk,
                status=ApplicationState.QUEUED.value,
                claimed_by=worker_id,
            )
            report.state_after = ApplicationState.QUEUED.value
        return self._print_report(report)

    def _print_report(self, report):
        self.stdout.write(
            f"job={report.job_id} ready={report.ready} "
            f"submitted={report.submitted}"
        )
        self.stdout.write(
            f"state: {report.state_before} -> {report.state_after}"
        )
        self.stdout.write(f"outcome: {report.outcome}")

        if report.blockers:
            self.stdout.write("blockers:")
            for blocker in report.blockers:
                self.stdout.write(f"  - {blocker}")

        self.stdout.write(
            f"fields_filled={report.fields_filled} "
            f"unresolved_required={report.unresolved_required}"
        )
        return report
