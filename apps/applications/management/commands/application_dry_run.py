"""Application dry-run for one QUEUED job (Phase 14/15).

Claims the job atomically, loads its application page in the EXISTING MAIN
authenticated application profile (``data/browser_profile`` — no other
profile is ever created or used), runs the existing FormScanner +
knowledge/answer pipeline via :class:`FormEngine` (fill + validate), prints
the structured report, then releases the claim back to QUEUED.

This command NEVER submits: the dry-run path contains no submit call and
no ``auto_submit`` flag. Real submission stays behind the explicit
``--auto-submit`` mode of the existing application entry points::

    python manage.py application_dry_run --job-id 123
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.applications.worker import build_worker_id
from apps.discovery import queue as discovery_queue
from apps.discovery.models import DiscoveredJob
from apps.forms.engine import FormEngine
from apps.knowledge.answering_policy import classify_answer_mode
from apps.pacing.state_machine import ApplicationState

logger = logging.getLogger(__name__)

PROFILE_PATH = Path("config/profile.json")
BROWSER_PROFILE_DIR = "data/browser_profile"


@dataclass
class DryRunFieldReport:
    question: str
    kind: str
    required: bool
    filled: bool
    answer_mode: str
    answer_reason: str


@dataclass
class DryRunReport:
    job_id: int
    company: str
    title: str
    provider: str
    source: str
    job_url: str
    application_url: str
    state_before: str
    state_after: str
    profile: str
    page_loaded: bool
    page_url: str
    form_detected: bool
    fields_detected: int
    fields_filled: int
    unresolved_required: int
    validation_passed: bool
    submitted: bool
    fields: list[DryRunFieldReport] = field(default_factory=list)

    def render(self) -> str:
        lines = [
            "JOB",
            f"  company={self.company}",
            f"  title={self.title}",
            f"  provider={self.provider}",
            f"  source={self.source}",
            f"  job_url={self.job_url}",
            f"  application_url={self.application_url or '-'}",
            "STATE",
            f"  before={self.state_before}",
            f"  after={self.state_after}",
            "APPLICATION",
            f"  profile={self.profile}",
            f"  page_loaded={self.page_loaded}",
            f"  form_detected={self.form_detected}",
            f"  fields_detected={self.fields_detected}",
            f"  fields_filled={self.fields_filled}",
            f"  unresolved_required={self.unresolved_required}",
            f"  validation={'passed' if self.validation_passed else 'FAILED'}",
            f"  submitted={self.submitted}",
            "ANSWERS",
        ]
        for f in self.fields:
            lines.append(
                f"  - {f.question[:80]!r} kind={f.kind} "
                f"required={f.required} filled={f.filled} "
                f"mode={f.answer_mode} ({f.answer_reason})"
            )
        return "\n".join(lines)


def run_application_dry_run(
    job: DiscoveredJob,
    *,
    profile: dict,
    page_factory,
    engine_factory=None,
    knowledge_path: str = "config/knowledge.json",
    max_passes: int = 5,
    state_before: str | None = None,
) -> DryRunReport:
    """Execute the dry-run against ``job`` (already claimed by the caller).

    ``page_factory`` is a context manager yielding a Playwright ``page``
    from the MAIN application profile. No secrets, cookies, tokens, or
    field values are ever included in the report.
    """
    target_url = job.application_url or job.canonical_url
    entry_state = state_before if state_before is not None else job.status
    factory = engine_factory or (
        lambda: FormEngine(
            profile=profile,
            knowledge_path=knowledge_path,
            max_passes=max_passes,
        )
    )
    with page_factory() as page:
        page.goto(target_url, wait_until="domcontentloaded", timeout=30_000)
        page_url = ""
        try:
            page_url = page.url or ""
        except Exception:
            pass
        engine = factory()
        outcome = engine.process(page)
        snapshot = outcome.result.snapshot
        filled_ids = {
            f.field_id for f in snapshot.fields if (f.value or f.checked)
        }
        unresolved_ids = {f.field_id for f in outcome.result.unresolved}
        field_reports = []
        for f in snapshot.fields:
            mode, reason = classify_answer_mode(
                f.question, field_kind=f.kind.value, required=f.required
            )
            field_reports.append(
                DryRunFieldReport(
                    question=f.question,
                    kind=f.kind.value,
                    required=f.required,
                    filled=f.field_id in filled_ids,
                    answer_mode=mode.value,
                    answer_reason=reason,
                )
            )
        unresolved_required = sum(
            1
            for f in snapshot.fields
            if f.required and f.field_id in unresolved_ids
        )
        report = DryRunReport(
            job_id=job.pk,
            company=job.company,
            title=job.title,
            provider=job.provider,
            source=(job.source_metadata or {}).get("ats_company")
            or (job.source_metadata or {}).get("discovery_source", ""),
            job_url=job.canonical_url,
            application_url=job.application_url or "",
            state_before=entry_state,
            state_after=entry_state,
            profile="main application profile",
            page_loaded=bool(page_url),
            page_url=page_url,
            form_detected=bool(snapshot.fields),
            fields_detected=len(snapshot.fields),
            fields_filled=outcome.result.filled,
            unresolved_required=unresolved_required,
            validation_passed=unresolved_required == 0
            and bool(snapshot.fields),
            submitted=False,
            fields=field_reports,
        )
    job.refresh_from_db()
    report.state_after = job.status
    return report


def _main_profile_page():
    """Context manager yielding a page on the MAIN authenticated profile.

    Same profile directory as the existing application system
    (``data/browser_profile``) — no discovery profile, no second profile.
    """
    from contextlib import contextmanager

    from playwright.sync_api import sync_playwright

    @contextmanager
    def _session():
        pw = sync_playwright().start()
        try:
            ctx = pw.chromium.launch_persistent_context(
                user_data_dir=BROWSER_PROFILE_DIR,
                headless=True,
                viewport={"width": 1440, "height": 1000},
            )
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            yield page
            ctx.close()
        finally:
            pw.stop()

    return _session()


class Command(BaseCommand):
    help = "Dry-run one QUEUED job: claim, scan, fill, validate, never submit."

    def add_arguments(self, parser):
        parser.add_argument("--job-id", type=int, required=True)
        parser.add_argument("--knowledge-path", default="config/knowledge.json")
        parser.add_argument("--max-passes", type=int, default=5)

    def handle(self, *args, **options):
        try:
            job = DiscoveredJob.objects.get(pk=options["job_id"])
        except DiscoveredJob.DoesNotExist as exc:
            raise CommandError(f"no job id={options['job_id']}") from exc
        if job.status != ApplicationState.QUEUED.value:
            raise CommandError(
                f"job id={job.pk} is {job.status}, expected QUEUED; "
                "refusing to touch application-owned state"
            )
        worker_id = build_worker_id()
        claimed = discovery_queue.claim_specific(job.pk, worker_id)
        if claimed is None:
            raise CommandError(
                f"job id={job.pk} could not be claimed (state changed?)"
            )
        try:
            profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            discovery_queue.release(
                job.pk,
                status=ApplicationState.QUEUED.value,
                claimed_by=worker_id,
            )
            raise CommandError(f"missing applicant profile {PROFILE_PATH}") from exc

        try:
            report = run_application_dry_run(
                claimed,
                profile=profile,
                page_factory=_main_profile_page,
                knowledge_path=options["knowledge_path"],
                max_passes=options["max_passes"],
                state_before=ApplicationState.QUEUED.value,
            )
        finally:
            discovery_queue.release(
                job.pk,
                status=ApplicationState.QUEUED.value,
                claimed_by=worker_id,
            )
        self.stdout.write(report.render())
        self.stdout.write(
            f"dry-run complete: submitted={report.submitted} "
            f"(claim released, job back to QUEUED)"
        )
