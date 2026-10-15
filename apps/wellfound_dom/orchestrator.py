"""Bulk pipeline for Wellfound DOM jobs.

Stages per job (pipeline labels; the DB uses the legal
:class:`apps.pacing.state_machine.ApplicationState` transitions)::

    discovered -> extracted -> eligible/filtered -> prepared
        -> awaiting_review/submitting -> submitted/failed/unknown

Safety contract:

- Modes: ``dry_run`` | ``review`` | ``submit``. ``submit`` is disabled by
  default and requires BOTH
  ``config/automation.yaml`` ``providers.wellfound.autonomousSubmissionAllowed``
  AND the explicit ``allow_submit=True`` flag. Anything else raises.
- ``dry_run`` / ``review`` perform zero submissions (the submitter hook is
  never called) and are side-effect free (no idempotency claim rows written;
  duplicates are detected with a read-only probe).
- A submission is only recorded as ``SUBMITTED`` after verifying company,
  role, required answers, and confirmation text; otherwise the job goes to
  ``UNKNOWN_SUBMISSION_STATE`` (never auto-retried).
- All browser/LLM operations (``extractor`` / ``submitter`` hooks) run
  OUTSIDE database transactions; transactions only wrap short ORM writes.
- Idempotency via :class:`apps.applications.sqlite_logger.AppliedJobsLogger`
  (canonical URL + external id dedup) and checkpoint resume via
  :class:`apps.discovery.models.DiscoveryRun` (jobs already in a terminal
  state are skipped).
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

from django.db import transaction

from apps.discovery.identity import canonicalize_url
from apps.discovery.models import (
    DiscoveredJob,
    DiscoveryRun,
    JobDiscoverySource,
    JobSnapshot,
)
from apps.discovery.queue import claim_specific, mark_ready
from apps.pacing.state_machine import (
    TERMINAL_STATES,
    ApplicationState,
    can_transition,
    transition,
)
from apps.wellfound_dom.guardrails import evaluate_job_fit

logger = logging.getLogger(__name__)

PROVIDER = "wellfound"

MODES = ("dry_run", "review", "submit")

#: Jobs in these DB states are never reprocessed within a run (checkpoint
#: resume). UNKNOWN_SUBMISSION_STATE is included: a job whose submission
#: outcome is unknown must never be auto-resubmitted.
RESUME_SKIP_STATES = frozenset(
    {
        ApplicationState.SUBMITTED.value,
        ApplicationState.FAILED.value,
        ApplicationState.BLOCKED.value,
        ApplicationState.DUPLICATE.value,
        ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
        # Prepared-for-review jobs are already actionable artifacts; a later
        # run must not silently re-prepare them.
        ApplicationState.AWAITING_HUMAN_REVIEW.value,
    }
)

#: Wellfound DOM scoring is sparse (few salary/skill signals), so the
#: default bar is lower than the global discovery threshold.
DEFAULT_MIN_SCORE = 35.0

ExtractorHook = Callable[[Any], dict[str, Any] | None]
SubmitterHook = Callable[[Any, DiscoveredJob], dict[str, Any] | None]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _resolve_search_config(
    search_config: dict[str, Any] | None,
) -> dict[str, Any]:
    if search_config is not None:
        return dict(search_config)
    try:
        from apps.wellfound_dom.guardrails import load_search_config

        return load_search_config()
    except Exception:
        return {}


def _submit_gate_allows(allow_submit_flag: bool) -> bool:
    """True only when automation.yaml allows wellfound autonomy AND flag set.

    Fail-closed: a missing ``wellfound`` provider entry means NOT allowed
    (the generic provider default must not enable submissions).
    """
    if not allow_submit_flag:
        return False
    try:
        from apps.pacing.config import get_automation_config

        cfg = get_automation_config()
        policy = (cfg.providers or {}).get(PROVIDER)
        if policy is None:
            return False
        return bool(policy.autonomous_submission_allowed)
    except Exception:
        return False


def _legal_set_status(job_id: int, current: str, target: str, *, where: str) -> bool:
    """Move a row to ``target`` via a legal, race-safe conditional update."""
    if current == target:
        return True
    try:
        source = ApplicationState(current)
        dest = ApplicationState(target)
    except ValueError:
        logger.warning("[wellfound] %s: unknown state %s -> %s", where, current, target)
        return False
    if not can_transition(source, dest):
        logger.debug(
            "[wellfound] %s: illegal transition %s -> %s refused", where, current, target
        )
        return False
    # Validate through the machine (raises on illegal), then apply atomically.
    transition(source, dest)
    updated = DiscoveredJob.objects.filter(pk=job_id, status=current).update(status=target)
    return updated == 1


def _verify_submission(
    normalized: Any, result: dict[str, Any] | None
) -> tuple[bool, str]:
    """Verify company/role/answers + confirmation text.

    Returns (ok, reason). Anything unverified -> UNKNOWN_SUBMISSION_STATE.
    """
    if not result:
        return False, "missing_submit_result"
    company_verified = bool(result.get("company_verified", result.get("company_match", False)))
    role_verified = bool(result.get("role_verified", result.get("role_match", False)))
    answers_complete = bool(
        result.get("required_answers_complete", result.get("answers_complete", False))
    )
    confirmation = str(result.get("confirmation_text", result.get("confirmation", "")) or "").strip()
    if not company_verified:
        return False, "company_not_verified"
    if not role_verified:
        return False, "role_not_verified"
    if not answers_complete:
        return False, "required_answers_incomplete"
    if not confirmation:
        return False, "confirmation_text_missing"
    return True, "verified"


def _extract_people_records(normalized: Any) -> list[dict[str, Any]]:
    """Pull LinkedIn contact records off the normalized job, if any."""
    meta = _get(normalized, "source_metadata", {}) or {}
    if isinstance(meta, dict):
        for key in ("people", "contacts", "linkedin_contacts"):
            records = meta.get(key)
            if isinstance(records, list) and records:
                return [r for r in records if isinstance(r, dict)]
    extra = _get(normalized, "contacts", None)
    if isinstance(extra, list):
        return [r for r in extra if isinstance(r, dict)]
    return []


class WellfoundBulkRun:
    """Bulk wellfound pipeline with checkpoint resume and summary counts."""

    def __init__(
        self,
        *,
        mode: str = "dry_run",
        batch_size: int = 10,
        min_score: float = DEFAULT_MIN_SCORE,
        per_run_limit: int = 100,
        run_id: str | None = None,
        allow_submit: bool = False,
        allow_partial: bool = False,
        search_config: dict[str, Any] | None = None,
        output_dir: str | Path = "data/wellfound_runs",
        extractor: ExtractorHook | None = None,
        submitter: SubmitterHook | None = None,
        worker_id: str | None = None,
        db_path: str | Path | None = None,
    ) -> None:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
        if mode == "submit" and not _submit_gate_allows(allow_submit):
            raise RuntimeError(
                "submit mode disabled: requires "
                "config/automation.yaml providers.wellfound."
                "autonomousSubmissionAllowed=true AND allow_submit=True"
            )
        self.mode = mode
        self.batch_size = max(1, int(batch_size))
        self.min_score = float(min_score)
        self.per_run_limit = max(1, int(per_run_limit))
        self.run_id = run_id or uuid.uuid4().hex[:12]
        self.allow_submit = bool(allow_submit)
        self.allow_partial = bool(allow_partial)
        self.search_config = _resolve_search_config(search_config)
        self.output_dir = Path(output_dir)
        self.extractor = extractor
        self.submitter = submitter
        self.worker_id = worker_id or f"wellfound-{self.run_id}"
        # Idempotency store path. Injectable so tests never touch the live
        # applied_jobs_tracking database.
        self.db_path = str(db_path) if db_path else None
        self._applied_logger: Any | None = None
        self._people_store: Any | None = None

    # -- lazy integrations (kept out of __init__ for testability) ---------

    @property
    def applied_logger(self) -> Any:
        if self._applied_logger is None:
            from apps.applications.sqlite_logger import AppliedJobsLogger

            self._applied_logger = (
                AppliedJobsLogger(self.db_path)
                if self.db_path
                else AppliedJobsLogger()
            )
        return self._applied_logger

    @property
    def people_store(self) -> Any | None:
        if self._people_store is None:
            try:
                from apps.outreach.people_store import PeopleCandidateStore

                self._people_store = PeopleCandidateStore()
            except Exception as exc:  # contacts are best-effort
                logger.debug("[wellfound] people store unavailable: %s", exc)
                self._people_store = None
        return self._people_store

    def _is_known_duplicate(self, canonical: str, dedup_key: str) -> bool:
        """Read-only idempotency probe (no writes; safe for dry-run/review)."""
        try:
            from apps.applications.sqlite_logger import SQLiteAppliedJobsLogger

            sqlite_logger = getattr(self.applied_logger, "sqlite_logger", None)
            db_path = Path(
                self.db_path
                or getattr(sqlite_logger, "db_path", "data/jobagent.db")
            )
            if not db_path.exists():
                return False
            canon = SQLiteAppliedJobsLogger._canonical_url(canonical or "")
            conn = sqlite3.connect(str(db_path), timeout=5)
            try:
                row = conn.execute(
                    "SELECT 1 FROM applied_jobs_tracking "
                    "WHERE job_id = ? OR (? != '' AND canonical_url = ?) LIMIT 1",
                    (f"wellfound:{dedup_key}", canon, canon),
                ).fetchone()
                return row is not None
            finally:
                conn.close()
        except Exception:
            return False

    # -- public API --------------------------------------------------------

    def run(self, jobs: Sequence[Any] | Iterable[Any]) -> dict[str, Any]:
        """Process ``jobs`` through the bulk pipeline.

        Returns ``{"run_id", "mode", "summary", "files_created"}``.
        """
        items = list(jobs)[: self.per_run_limit]
        discovery_run = self._ensure_discovery_run(len(items))

        summary: dict[str, int] = {
            "total": len(items),
            "discovered": 0,
            "extracted": 0,
            "eligible": 0,
            "filtered": 0,
            "deferred": 0,
            "prepared": 0,
            "awaiting_review": 0,
            "submitting": 0,
            "submitted": 0,
            "failed": 0,
            "unknown": 0,
            "duplicates": 0,
            "resumed_skipped": 0,
            "contacts_upserted": 0,
        }
        details: list[dict[str, Any]] = []

        for start in range(0, len(items), self.batch_size):
            for normalized in items[start : start + self.batch_size]:
                try:
                    outcome = self._process_one(normalized, summary)
                except Exception as exc:  # per-job isolation; never abort run
                    logger.warning("[wellfound] job failed: %s: %s", type(exc).__name__, exc)
                    summary["failed"] += 1
                    outcome = {
                        "stage": "failed",
                        "score": 0.0,
                        "reasons": [f"exception:{type(exc).__name__}"],
                        "title": _get(normalized, "title", ""),
                        "company": _get(normalized, "company", ""),
                        "canonical_url": str(_get(normalized, "canonical_url", "") or ""),
                        "external_id": str(_get(normalized, "external_job_id", "") or ""),
                    }
                details.append(outcome)

        files_created = self._write_report(summary, details)
        try:
            discovery_run.status = "COMPLETED"
            discovery_run.finished_at = _now()
            discovery_run.save(update_fields=["status", "finished_at"])
        except Exception:
            pass
        return {
            "run_id": self.run_id,
            "mode": self.mode,
            "summary": summary,
            "files_created": files_created,
        }

    # -- internals ---------------------------------------------------------

    def _ensure_discovery_run(self, candidate_count: int) -> DiscoveryRun:
        run, _ = DiscoveryRun.objects.get_or_create(
            run_id=self.run_id,
            defaults={
                "provider": PROVIDER,
                "query": f"wellfound_bulk:{self.mode}",
                "status": "RUNNING",
                "candidates": candidate_count,
            },
        )
        if run.status != "RUNNING":
            run.status = "RUNNING"
            run.save(update_fields=["status"])
        return run

    def _lookup_existing(
        self, provider: str, external_id: str | None, canonical: str
    ) -> DiscoveredJob | None:
        if external_id:
            job = DiscoveredJob.objects.filter(
                provider=provider, external_job_id=external_id
            ).first()
            if job is not None:
                return job
        if canonical:
            return DiscoveredJob.objects.filter(
                provider=provider, canonical_url=canonical
            ).first()
        return None

    def _process_one(self, normalized: Any, summary: dict[str, int]) -> dict[str, Any]:
        provider = str(_get(normalized, "provider", PROVIDER) or PROVIDER)
        raw_url = str(
            _get(normalized, "canonical_url", "") or _get(normalized, "job_url", "") or ""
        )
        try:
            canonical = canonicalize_url(raw_url) if raw_url else ""
        except Exception:
            canonical = raw_url
        external_id = str(_get(normalized, "external_job_id", "") or "").strip() or None
        title = str(_get(normalized, "title", "") or "")
        company = str(_get(normalized, "company", "") or "")

        def detail(stage: str, score: float, reasons: list[str]) -> dict[str, Any]:
            return {
                "stage": stage,
                "score": score,
                "reasons": reasons,
                "title": title,
                "company": company,
                "canonical_url": canonical,
                "external_id": external_id or "",
            }

        # --- checkpoint resume: skip jobs already terminal (DB read only). ---
        existing = self._lookup_existing(provider, external_id, canonical)
        if existing is not None and (
            existing.status in RESUME_SKIP_STATES
            or existing.status in {s.value for s in TERMINAL_STATES}
        ):
            summary["resumed_skipped"] += 1
            return detail(
                "resumed_skipped", float(existing.score or 0.0), ["checkpoint_terminal_skip"]
            )

        # --- browser/LLM extraction hook (OUTSIDE any DB transaction). ---
        jd_text = str(_get(normalized, "description", "") or "")
        if self.extractor is not None:
            try:
                updates = self.extractor(normalized)
            except Exception as exc:
                logger.warning("[wellfound] extractor failed for %r: %s", canonical, exc)
                updates = None
            if isinstance(updates, dict):
                extra_desc = str(updates.get("description") or updates.get("jd_text") or "")
                if extra_desc:
                    jd_text = f"{jd_text}\n{extra_desc}".strip() if jd_text else extra_desc

        # --- discovered: upsert + snapshot + provenance (short DB txn). ---
        with transaction.atomic():
            job, created = DiscoveredJob.objects.get_or_create(
                provider=provider,
                canonical_url=canonical or raw_url or f"wellfound:{uuid.uuid4().hex}",
                defaults=dict(
                    external_job_id=external_id,
                    title=title[:255] or "unknown",
                    company=company or "unknown",
                    description=jd_text,
                    location=_get(normalized, "location", ""),
                    remote=_get(normalized, "remote"),
                    employment_type=_get(normalized, "employment_type", ""),
                    salary_min=_get(normalized, "salary_min"),
                    salary_max=_get(normalized, "salary_max"),
                    currency=_get(normalized, "currency", ""),
                    skills=list(_get(normalized, "skills", []) or []),
                    application_url=_get(normalized, "application_url", "") or raw_url,
                    application_provider=_get(normalized, "application_provider", "") or PROVIDER,
                    source_metadata=dict(_get(normalized, "source_metadata", {}) or {}),
                    parser_version=str(_get(normalized, "parser_version", "") or "wellfound_dom.v1"),
                    status=ApplicationState.DISCOVERED.value,
                ),
            )
            if created:
                JobSnapshot.objects.create(
                    job=job,
                    raw_title=title[:255],
                    raw_company=company[:255],
                    raw_description=(jd_text or "")[:10000],
                    raw_location=str(_get(normalized, "location", "") or "")[:255],
                    raw_url=canonical or raw_url,
                    raw_metadata=dict(_get(normalized, "source_metadata", {}) or {}),
                    source_timestamp=_now(),
                    parser_version=job.parser_version or "wellfound_dom.v1",
                )
                JobDiscoverySource.objects.get_or_create(
                    job=job,
                    run_id=self.run_id,
                    provider=provider,
                    defaults={"query": f"wellfound_bulk:{self.mode}"},
                )
        summary["discovered"] += 1
        summary["extracted"] += 1  # DOM description available on the row.

        # --- guardrails (pure CPU, outside transactions). ---
        decision = evaluate_job_fit(
            normalized,
            jd_text,
            search_config=self.search_config,
            allow_partial=self.allow_partial,
        )

        if decision.stage == "deferred":
            _legal_set_status(
                job.pk, job.status, ApplicationState.FILTERED.value, where=f"job={job.pk}"
            )
            summary["deferred"] += 1
            summary["filtered"] += 1
            self._merge_metadata(
                job.pk, {"wellfound_stage": "deferred", "wellfound_reasons": decision.reasons}
            )
            return detail("deferred", decision.score_total, decision.reasons)

        if not decision.eligible:
            _legal_set_status(
                job.pk, job.status, ApplicationState.FILTERED.value, where=f"job={job.pk}"
            )
            summary["filtered"] += 1
            self._merge_metadata(
                job.pk, {"wellfound_stage": "filtered", "wellfound_reasons": decision.reasons}
            )
            return detail("filtered", decision.score_total, decision.reasons)

        # --- score gate (sparse DOM scoring -> default 60, configurable). ---
        if decision.score_total < self.min_score:
            reasons = [
                *decision.reasons,
                f"low_score:{decision.score_total:g}_below_{self.min_score:g}",
            ]
            _legal_set_status(
                job.pk, job.status, ApplicationState.FILTERED.value, where=f"job={job.pk}"
            )
            summary["filtered"] += 1
            self._merge_metadata(
                job.pk, {"wellfound_stage": "filtered", "wellfound_reasons": reasons}
            )
            return detail("filtered", decision.score_total, reasons)

        summary["eligible"] += 1
        with transaction.atomic():
            DiscoveredJob.objects.filter(pk=job.pk).update(
                score=decision.score_total,
                description=jd_text or job.description,
            )
            job.refresh_from_db()
        self._merge_metadata(
            job.pk,
            {
                "wellfound_stage": "eligible",
                "wellfound_reasons": decision.reasons,
                "wellfound_score": decision.score_total,
            },
        )

        # --- prepared: enter the queue (DISCOVERED -> QUEUED when passing). ---
        # A row deferred by an earlier run (e.g. before --wellfound-allow-partial)
        # can be re-evaluated: FILTERED -> QUEUED is a legal transition.
        if job.status == ApplicationState.FILTERED.value:
            _legal_set_status(
                job.pk, job.status, ApplicationState.QUEUED.value, where=f"job={job.pk}"
            )
            job.refresh_from_db()
        mark_ready(job, threshold=self.min_score)
        job.refresh_from_db()
        if job.status not in (ApplicationState.QUEUED.value, ApplicationState.PREPARING.value):
            # Could not enter queue (e.g. owned/filtered concurrently).
            summary["filtered"] += 1
            return detail(
                "filtered", decision.score_total, [*decision.reasons, "queue_entry_refused"]
            )
        summary["prepared"] += 1

        # --- idempotency gate (canonical URL + external id dedup). ---
        # Submit mode writes a claim; dry-run/review use a read-only probe
        # so they stay side-effect free.
        dedup_key = external_id or canonical
        if self.mode == "submit":
            try:
                claimed = self.applied_logger.claim(
                    job_id=f"wellfound:{dedup_key}",
                    title=title,
                    company=company,
                    application_type="wellfound",
                    application_url=canonical,
                    location=str(_get(normalized, "location", "") or ""),
                )
            except Exception as exc:
                logger.warning("[wellfound] idempotency check failed: %s", exc)
                claimed = True  # fail open to pipeline; submit gate still protects.
            duplicate = not claimed
        else:
            duplicate = self._is_known_duplicate(canonical, dedup_key)
        if duplicate:
            _legal_set_status(
                job.pk, job.status, ApplicationState.DUPLICATE.value, where=f"job={job.pk}"
            )
            summary["duplicates"] += 1
            return detail(
                "duplicate",
                decision.score_total,
                [*decision.reasons, "duplicate_canonical_or_external_id"],
            )

        # --- LinkedIn contacts (dedup via PeopleCandidateStore; best-effort). ---
        # The upsert itself runs outside any discovery-table transaction.
        records = _extract_people_records(normalized)
        if records:
            try:
                store = self.people_store
                if store is not None:
                    store.upsert_discovery(
                        records,
                        company=company,
                        company_url=str(_get(normalized, "company_url", "") or ""),
                        source_page=canonical,
                    )
                    summary["contacts_upserted"] += len(records)
            except Exception as exc:
                logger.debug("[wellfound] contacts upsert skipped: %s", exc)

        # --- review / dry-run: hold for human, zero submissions. ---
        if self.mode in ("dry_run", "review"):
            claimed_row = claim_specific(job.pk, self.worker_id)
            if claimed_row is not None:
                job = claimed_row
            _legal_set_status(
                job.pk, job.status, ApplicationState.READY.value, where=f"job={job.pk}"
            )
            job.refresh_from_db()
            _legal_set_status(
                job.pk,
                job.status,
                ApplicationState.AWAITING_HUMAN_REVIEW.value,
                where=f"job={job.pk}",
            )
            summary["awaiting_review"] += 1
            return detail("awaiting_review", decision.score_total, decision.reasons)

        # --- submit: verified submission only. ---
        assert self.mode == "submit"  # gate enforced in __init__.
        claimed_row = claim_specific(job.pk, self.worker_id)
        if claimed_row is not None:
            job = claimed_row
        _legal_set_status(
            job.pk, job.status, ApplicationState.READY.value, where=f"job={job.pk}"
        )
        job.refresh_from_db()
        _legal_set_status(
            job.pk, job.status, ApplicationState.SUBMITTING.value, where=f"job={job.pk}"
        )
        job.refresh_from_db()
        summary["submitting"] += 1

        # Browser submission happens OUTSIDE any DB transaction.
        submit_result: dict[str, Any] | None = None
        submit_error: str | None = None
        if self.submitter is None:
            submit_error = "no_submitter_configured"
        else:
            try:
                submit_result = self.submitter(normalized, job)
            except Exception as exc:
                submit_error = f"{type(exc).__name__}:{exc}"

        if submit_error is not None:
            _legal_set_status(
                job.pk, job.status, ApplicationState.FAILED.value, where=f"job={job.pk}"
            )
            try:
                self.applied_logger.record(
                    job_id=f"wellfound:{dedup_key}",
                    title=title,
                    company=company,
                    status="failed",
                    note=submit_error[:500],
                    application_type="wellfound",
                    application_url=canonical,
                )
            except Exception:
                pass
            summary["failed"] += 1
            return detail("failed", decision.score_total, [*decision.reasons, submit_error])

        ok, verify_reason = _verify_submission(normalized, submit_result)
        if not ok:
            # Unverifiable outcome -> UNKNOWN, never auto-retried.
            with transaction.atomic():
                DiscoveredJob.objects.filter(pk=job.pk).update(submission_unknown=True)
                job.refresh_from_db()
            _legal_set_status(
                job.pk,
                job.status,
                ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
                where=f"job={job.pk}",
            )
            job.refresh_from_db()
            if job.status != ApplicationState.UNKNOWN_SUBMISSION_STATE.value:
                # Lost a race or took an alternate path; route via VERIFYING.
                _legal_set_status(
                    job.pk, job.status, ApplicationState.VERIFYING.value, where=f"job={job.pk}"
                )
                job.refresh_from_db()
                _legal_set_status(
                    job.pk,
                    job.status,
                    ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
                    where=f"job={job.pk}",
                )
            try:
                self.applied_logger.record(
                    job_id=f"wellfound:{dedup_key}",
                    title=title,
                    company=company,
                    status="confirmation_wait",
                    note=f"UNKNOWN_SUBMISSION_STATE:{verify_reason}"[:500],
                    application_type="wellfound",
                    application_url=canonical,
                )
            except Exception:
                pass
            summary["unknown"] += 1
            return detail(
                "unknown", decision.score_total, [*decision.reasons, f"unverified:{verify_reason}"]
            )

        _legal_set_status(
            job.pk, job.status, ApplicationState.VERIFYING.value, where=f"job={job.pk}"
        )
        job.refresh_from_db()
        _legal_set_status(
            job.pk, job.status, ApplicationState.SUBMITTED.value, where=f"job={job.pk}"
        )
        try:
            self.applied_logger.record(
                job_id=f"wellfound:{dedup_key}",
                title=title,
                company=company,
                status="applied",
                note=str((submit_result or {}).get("confirmation_text", ""))[:500],
                application_type="wellfound",
                application_url=canonical,
            )
        except Exception:
            pass
        summary["submitted"] += 1
        return detail("submitted", decision.score_total, decision.reasons)

    def _merge_metadata(self, job_id: int, extra: dict[str, Any]) -> None:
        try:
            with transaction.atomic():
                row = (
                    DiscoveredJob.objects.filter(pk=job_id)
                    .values_list("source_metadata", flat=True)
                    .first()
                )
                merged = dict(row or {})
                merged.update(extra)
                DiscoveredJob.objects.filter(pk=job_id).update(source_metadata=merged)
        except Exception as exc:
            logger.debug("[wellfound] metadata merge skipped for %s: %s", job_id, exc)

    def _write_report(
        self, summary: dict[str, int], details: list[dict[str, Any]]
    ) -> list[str]:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        report = {
            "run_id": self.run_id,
            "provider": PROVIDER,
            "mode": self.mode,
            "min_score": self.min_score,
            "generated_at": _now().isoformat(),
            "summary": dict(summary),
            "jobs": details,
        }
        path = self.output_dir / f"{self.run_id}.json"
        path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        return [str(path)]
