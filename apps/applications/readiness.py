"""Submission-readiness gate + human review checkpoint (Phases 9-10).

No mass submission: an application becomes submittable only after
(1) the readiness gate passes on observed state, and (2) the operator
explicitly approves THAT job id (per-job approval ledger — a global
"submit all" flag is not accepted here).

Dry-runs and automated tests are structurally incapable of submitting:
nothing in this module performs a submit click; approval merely records
that a human reviewed the evidence bundle.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


APPROVAL_LEDGER = Path("data/review_approvals.jsonl")


@dataclass
class ReadinessInput:
    job_id: int = 0
    company: str = ""
    title: str = ""
    provider: str = ""
    application_url: str = ""
    final_url: str = ""
    applicant_id: str = ""
    expected_applicant_id: str = ""
    required_detected: int = 0
    required_answered: int = 0
    required_verified: int = 0
    required_unresolved: list[str] = field(default_factory=list)
    required_documents: list[str] = field(default_factory=list)
    documents_attached: list[str] = field(default_factory=list)
    declarations_held: list[str] = field(default_factory=list)
    validation_errors: list[Any] = field(default_factory=list)
    unsupported_required: list[str] = field(default_factory=list)
    already_submitted: bool = False
    submission_unknown: bool = False
    idempotency_clear: bool = True
    claim_owner_ok: bool = True
    url_matches_job: bool = True


def readiness_gate(data: ReadinessInput) -> dict[str, Any]:
    """Evaluate submission readiness on observed state (no assumptions).

    Every check is explicit; any unknown blocks. Returns a report dict
    with ``ready`` bool and ``blockers`` list.
    """
    blockers: list[str] = []

    if not data.url_matches_job:
        blockers.append("application URL does not match the queued job")
    if data.expected_applicant_id and (
            data.applicant_id != data.expected_applicant_id):
        blockers.append("applicant identity does not match expected profile")
    if data.already_submitted:
        blockers.append("job already submitted (duplicate prevented)")
    if data.submission_unknown:
        blockers.append("ambiguous prior outcome (UNKNOWN_SUBMISSION_STATE)")
    if not data.idempotency_clear:
        blockers.append("idempotency check did not pass")
    if not data.claim_owner_ok:
        blockers.append("queue claim not owned by this worker")
    if data.required_unresolved:
        blockers.append(
            f"{len(data.required_unresolved)} required question(s) unresolved: "
            + ", ".join(data.required_unresolved[:5]))
    if data.declarations_held:
        blockers.append(
            f"{len(data.declarations_held)} declaration(s) held for review: "
            + ", ".join(data.declarations_held[:5]))
    missing_docs = [d for d in (data.required_documents or [])
                    if d not in (data.documents_attached or [])]
    if missing_docs:
        blockers.append(
            f"required document(s) not attached: {', '.join(missing_docs)}")
    if data.validation_errors:
        blockers.append(
            f"{len(data.validation_errors)} blocking validation error(s)")
    if data.unsupported_required:
        blockers.append(
            "unsupported required control(s): "
            + ", ".join(data.unsupported_required[:5]))
    if data.required_detected and (
            data.required_verified < data.required_detected):
        blockers.append(
            f"only {data.required_verified}/{data.required_detected} "
            "required fields value-verified")

    return {
        "job_id": data.job_id,
        "company": data.company,
        "title": data.title,
        "provider": data.provider,
        "application_url": data.application_url,
        "ready": not blockers,
        "blockers": blockers,
        "required_detected": data.required_detected,
        "required_answered": data.required_answered,
        "required_verified": data.required_verified,
        "required_unresolved": list(data.required_unresolved),
        "declarations_held": list(data.declarations_held),
        "documents_attached": list(data.documents_attached),
        "checked_at": time.time(),
    }


def render_review(job: dict[str, Any], readiness: dict[str, Any],
                  extra: dict[str, Any] | None = None) -> str:
    """Human-readable review checkpoint (Phase 10)."""
    extra = extra or {}
    lines = [
        "APPLICATION REVIEW CHECKPOINT",
        f"company: {job.get('company', '?')}",
        f"title: {job.get('title', '?')}",
        f"url: {job.get('application_url', readiness.get('application_url', '?'))}",
        f"applicant: {job.get('applicant_id', '?')}",
        f"provider: {readiness.get('provider', '?')}",
        "",
        f"required: detected={readiness.get('required_detected', 0)} "
        f"answered={readiness.get('required_answered', 0)} "
        f"verified={readiness.get('required_verified', 0)}",
        f"unresolved: {readiness.get('required_unresolved') or 'none'}",
        f"declarations held: {readiness.get('declarations_held') or 'none'}",
        f"documents: {readiness.get('documents_attached') or 'none'}",
        f"validation errors: "
        f"{(readiness.get('blockers') and [b for b in readiness['blockers'] if 'validation' in b]) or 'none'}",
        f"idempotency: {'BLOCKED' if any('idempotency' in b or 'already submitted' in b or 'UNKNOWN' in b for b in readiness.get('blockers', [])) else 'clear'}",
        "",
        f"READY: {'YES' if readiness.get('ready') else 'NO'}",
    ]
    if readiness.get("blockers"):
        lines.append("blockers:")
        lines.extend(f"  - {b}" for b in readiness["blockers"])
    if extra.get("answers"):
        lines.append("required answers:")
        for q, a in list(extra["answers"].items())[:30]:
            lines.append(f"  - {q}: {a.get('answer', '?')} [{a.get('source', '?')}]")
    if extra.get("warnings"):
        lines.append("warnings:")
        lines.extend(f"  - {w}" for w in extra["warnings"])
    return "\n".join(lines)


def approve(job_id: int, approver: str,
            ledger: Path = APPROVAL_LEDGER) -> dict[str, Any]:
    """Record explicit per-job approval. One job id only — never 'all'."""
    if isinstance(job_id, str) or job_id in ("all", "*", 0, "0"):
        raise ValueError("approve() requires one specific job id")
    record = {"job_id": int(job_id), "approver": approver,
              "at": time.time()}
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record


def is_approved(job_id: int, ledger: Path = APPROVAL_LEDGER) -> bool:
    """True only when this exact job id has a ledger approval."""
    try:
        lines = ledger.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    for line in lines:
        try:
            record = json.loads(line)
        except Exception:
            continue
        try:
            if int(record.get("job_id", -1)) == int(job_id):
                return True
        except (TypeError, ValueError):
            continue
    return False
