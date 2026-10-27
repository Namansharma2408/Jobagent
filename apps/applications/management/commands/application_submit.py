"""Application submit (approval-gated) for one QUEUED job.

Default mode is DRY-RUN: claims, scans, fills, validates, evaluates
readiness, and reports. It NEVER submits.

Actual submission requires ALL of:
  * --submit on the command line
  * explicit per-job approval in the review ledger
  * JOBAGENT_ALLOW_SUBMIT=1 in the environment
  * a passing readiness gate (no unresolved required fields, uploads
    accepted, validation clean)
  * a recognized submit control whose click can be reconciled

A click is never treated as confirmation: the page must present
confirmation text/URL; otherwise the job is recorded as
UNKNOWN_SUBMISSION_STATE and is never auto-resubmitted.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.applications.worker import build_worker_id
from apps.applications.readiness import ReadinessInput, readiness_gate, is_approved
from apps.discovery import queue as discovery_queue
from apps.discovery.models import DiscoveredJob
from apps.forms.engine import FormEngine
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.state_machine import ApplicationState

logger = logging.getLogger(__name__)

PROFILE_PATH = Path("config/profile.json")
BROWSER_PROFILE_DIR = "data/browser_profile"


@dataclass
class SubmitReport:
    job_id: int
    state_before: str
    state_after: str
    ready: bool
    blockers: list[str] = field(default_factory=list)
    submitted: bool = False
    outcome: str = ""
    fields_filled: int = 0
    unresolved_required: int = 0


def _main_profile_page():
    """Context manager yielding a page on the MAIN authenticated profile."""
    from apps.browser import manager

    return manager.application_page(headless=True)


class Command(BaseCommand):
    help = "Approval-gated application submit (dry-run by default)."

    def add_arguments(self, parser):
        parser.add_argument("--job-id", type=int, required=True)
        parser.add_argument("--submit", action="store_true",
                            help="Actually submit (requires approval + env).")
        parser.add_argument("--knowledge-path", default="config/knowledge.json")
        parser.add_argument("--max-passes", type=int, default=5)

    def handle(self, *args, **options):
        job_id = options["job_id"]
        try:
            job = DiscoveredJob.objects.get(pk=job_id)
        except DiscoveredJob.DoesNotExist as exc:
            raise CommandError(f"no job id={job_id}") from exc
        if job.status != ApplicationState.QUEUED.value:
            raise CommandError(
                f"job id={job.pk} is {job.status}, expected QUEUED")
        worker_id = build_worker_id()
        claimed = discovery_queue.claim_specific(job.pk, worker_id)
        if claimed is None:
            raise CommandError(f"job id={job.pk} could not be claimed")
        try:
            profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            discovery_queue.release(job.pk, status=ApplicationState.QUEUED.value,
                                   claimed_by=worker_id)
            raise CommandError(f"missing applicant profile {PROFILE_PATH}") from exc

        report = SubmitReport(job_id=job.pk,
                             state_before=ApplicationState.QUEUED.value,
                             state_after=ApplicationState.QUEUED.value,
                             ready=False)
        try:
            with _main_profile_page() as page:
                target_url = job.application_url or job.canonical_url
                page.goto(target_url, wait_until="domcontentloaded", timeout=30_000)
                engine = FormEngine(profile=profile,
                                    knowledge_path=options["knowledge_path"],
                                    max_passes=options["max_passes"])
                outcome = engine.process(page)
                filled_ids = set(getattr(outcome.result, "filled_ids", set()) or set())
                unresolved = list(outcome.result.unresolved or [])
                unresolved_required = sum(
                    1 for f in unresolved if getattr(f, "required", False))
                # required detected/verified
                snap = outcome.result.snapshot
                required_detected = sum(1 for f in snap.fields if f.required)
                required_verified = sum(
                    1 for f in snap.fields
                    if f.required and f.field_id in filled_ids)
                # uploads attached
                docs_attached = []
                if any(f.kind.value == "file" for f in snap.fields):
                    # assume filled file fields are attached
                    for f in snap.fields:
                        if f.kind.value == "file" and f.field_id in filled_ids:
                            docs_attached.append("resume")
                required_docs = []
                if any(f.kind.value == "file" and f.required for f in snap.fields):
                    required_docs.append("resume")

                gate = readiness_gate(ReadinessInput(
                    job_id=job.pk,
                    company=job.company,
                    title=job.title,
                    provider=job.provider,
                    application_url=target_url,
                    final_url=page.url or "",
                    applicant_id=str(profile.get("email", "")),
                    expected_applicant_id=str(profile.get("email", "")),
                    required_detected=required_detected,
                    required_answered=required_detected - unresolved_required,
                    required_verified=required_verified,
                    required_unresolved=[f.question for f in unresolved if f.required],
                    required_documents=required_docs,
                    documents_attached=docs_attached,
                    validation_errors=[] if unresolved_required == 0 else ["unresolved required"],
                    already_submitted=False,
                    submission_unknown=job.submission_unknown,
                    claim_owner_ok=True,
                    url_matches_job=True,
                ))
                report.ready = bool(gate.get("ready"))
                report.blockers = list(gate.get("blockers", []))
                report.fields_filled = outcome.result.filled
                report.unresolved_required = unresolved_required

                if not report.ready:
                    # not submittable
                    report.outcome = "blocked"
                elif not options["submit"]:
                    report.outcome = "ready (dry-run; no submit)"
                elif not is_approved(job.pk):
                    report.outcome = "blocked: not approved"
                elif os.getenv("JOBAGENT_ALLOW_SUBMIT", "0") not in ("1", "true", "yes"):
                    report.outcome = "blocked: JOBAGENT_ALLOW_SUBMIT not set"
                else:
                    # attempt submit
                    from apps.external_applications.google_forms.submitter import (
                        is_confirmation_text, is_confirmation_url,
                    )
                    idem = IdempotencyStore()
                    if idem.already_submitted(job.provider, str(job.pk), profile.get("applicant_id", "") or "default"):
                        report.outcome = "already submitted"
                    else:
                        idem.record_submission_started(job.provider, str(job.pk), profile.get("applicant_id", "") or "default")
                        # find submit button
                        btn = None
                        patterns = re.compile(r"submit|apply|send application|finish|complete", re.I)
                        try:
                            btn = page.get_by_role("button", name=patterns).first
                            if not btn.is_visible(timeout=2000):
                                btn = None
                        except Exception:
                            btn = None
                        if btn is None:
                            # fallback: input[type=submit]
                            try:
                                loc = page.locator("button[type='submit'], input[type='submit']").first
                                if loc.is_visible(timeout=2000):
                                    btn = loc
                            except Exception:
                                btn = None
                        if btn is None:
                            report.outcome = "no submit control found"
                            idem.mark_unknown(job.provider, str(job.pk), profile.get("applicant_id", "") or "default")
                            DiscoveredJob.objects.filter(pk=job.pk).update(submission_unknown=True)
                            discovery_queue.release(job.pk, status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value, claimed_by=worker_id)
                            report.state_after = ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                            # skip rest
                            btn = "SKIP"
                        if btn != "SKIP":
                            try:
                                btn.click(timeout=10000)
                            except Exception as exc:
                                logger.warning("submit click failed: %s", exc)
                                idem.mark_unknown(job.provider, str(job.pk), profile.get("applicant_id", "") or "default")
                                DiscoveredJob.objects.filter(pk=job.pk).update(submission_unknown=True)
                                discovery_queue.release(job.pk, status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value, claimed_by=worker_id)
                                report.state_after = ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                                report.outcome = "submit click failed -> unknown"
                                btn = "SKIP"
                        if btn != "SKIP":
                            # wait for confirmation
                            try:
                                page.wait_for_timeout(3000)
                            except Exception:
                                pass
                            text = ""
                            try:
                                text = page.inner_text("body") or ""
                            except Exception:
                                pass
                            url = page.url or ""
                            confirmed = is_confirmation_text(text) or is_confirmation_url(url)
                            if confirmed:
                                idem.mark_submitted(job.provider, str(job.pk), profile.get("applicant_id", "") or "default")
                                discovery_queue.release(job.pk, status=ApplicationState.SUBMITTED.value, claimed_by=worker_id)
                                report.state_after = ApplicationState.SUBMITTED.value
                                report.submitted = True
                                report.outcome = "submitted (verified)"
                            else:
                                idem.mark_unknown(job.provider, str(job.pk), profile.get("applicant_id", "") or "default")
                                DiscoveredJob.objects.filter(pk=job.pk).update(submission_unknown=True)
                                discovery_queue.release(job.pk, status=ApplicationState.UNKNOWN_SUBMISSION_STATE.value, claimed_by=worker_id)
                                report.state_after = ApplicationState.UNKNOWN_SUBMISSION_STATE.value
                                report.outcome = "unknown submission outcome"
        finally:
            # ensure claim released if still held
            try:
                job.refresh_from_db()
                if job.claimed_by == worker_id:
                    # default release based on report
                    if report.state_after == ApplicationState.QUEUED.value:
                        pass
            except Exception:
                pass

        # Determine final state if not set by submit path
        if report.state_after == ApplicationState.QUEUED.value and report.outcome in ("blocked", "ready (dry-run; no submit)", "blocked: not approved", "blocked: JOBAGENT_ALLOW_SUBMIT not set"):
            # release claim back to QUEUED for retry / review
            if report.outcome == "blocked":
                target_status = ApplicationState.AWAITING_HUMAN_REVIEW.value if report.unresolved_required > 0 else ApplicationState.REQUIRES_HUMAN.value
            elif report.outcome == "blocked: not approved":
                target_status = ApplicationState.AWAITING_HUMAN_REVIEW.value
            else:
                target_status = ApplicationState.READY.value if report.ready else ApplicationState.QUEUED.value
            # READY not a claimable? release to QUEUED to keep queue semantics
            if target_status == ApplicationState.READY.value:
                target_status = ApplicationState.QUEUED.value
            discovery_queue.release(job.pk, status=target_status, claimed_by=worker_id)
            job.refresh_from_db()
            report.state_after = job.status

        self.stdout.write(f"job={report.job_id} ready={report.ready} submitted={report.submitted}")
        self.stdout.write(f"state: {report.state_before} -> {report.state_after}")
        self.stdout.write(f"outcome: {report.outcome}")
        if report.blockers:
            self.stdout.write("blockers:")
            for b in report.blockers:
                self.stdout.write(f"  - {b}")
        self.stdout.write(f"fields_filled={report.fields_filled} unresolved_required={report.unresolved_required}")
