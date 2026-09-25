"""Field lifecycle + correlation logging — Phase 0 items 1, 3, 5, 6, 7.

Every log line in the form pipeline should carry:
    [run=<run_id> app=<app_id> job=<job_id> pass=<n> field=<field_id> state=<state>]

Helpers here build that prefix and emit the structured lifecycle:
    FIELD_DISCOVERED -> RESOLVER -> EXECUTOR (before/after) -> VERIFY
with PII masking applied at the format site.

Usage:
    from apps.observability.field_trace import format_prefix, log_field_event
    prefix = format_prefix(run_id=..., application_id=..., job_id=...,
                           form_pass=..., field_id=..., state=...)
    log_field_event(logger, "FIELD_DISCOVERED", prefix, question=..., kind=..., ...)
"""
from __future__ import annotations

import logging
from typing import Any

from apps.observability.pii import mask_value, sanitize_for_log, truncate_for_log


def format_prefix(
    *,
    run_id: str = "",
    application_id: str = "",
    job_id: str = "",
    form_pass: Any = "",
    field_id: str = "",
    state: str = "",
) -> str:
    parts = []
    if run_id:
        parts.append(f"run={run_id}")
    if application_id:
        parts.append(f"app={application_id}")
    if job_id:
        parts.append(f"job={job_id}")
    if form_pass != "" and form_pass is not None:
        parts.append(f"pass={form_pass}")
    if field_id:
        fid = str(field_id)
        parts.append(f"field={fid[:12]}")
    if state:
        parts.append(f"state={state}")
    if not parts:
        return ""
    return "[" + " ".join(parts) + "]"


def _kv(key: str, value: object, *, hint: str = "", max_len: int = 120) -> str:
    if key in {"answer", "before", "after", "expected", "actual", "value"}:
        masked = mask_value(value, field_hint=hint or key)
        return f"{key}={masked!r}"
    text = truncate_for_log(value, max_len)
    return f"{key}={text!r}"


def log_field_event(
    logger: logging.Logger,
    event: str,
    prefix: str,
    level: int = logging.INFO,
    code: str = "",
    **fields: Any,
) -> None:
    """Emit a single structured field-lifecycle line.

    `question`/`answer`-like values are masked/truncated automatically.
    """
    hint = str(fields.get("question", "") or fields.get("field_hint", ""))
    parts = [prefix, event] if prefix else [event]
    if code:
        parts.append(f"CODE={code}")
        # Counted downstream by the root-logger filter in
        # apps.observability.code_stats (installed from
        # apps.core.logging.setup_logging) — no explicit record here
        # to avoid double counting.
    for key, value in fields.items():
        if key == "field_hint":
            continue
        if value is None:
            continue
        if key in {"question", "matched", "answer", "before", "after",
                   "expected", "actual", "value", "locator", "kind",
                   "required", "score", "confidence", "source", "reason",
                   "candidates", "action", "result", "context_src"}:
            parts.append(_kv(key, value, hint=hint))
        else:
            parts.append(_kv(key, value, hint=hint))
    try:
        logger.log(level, sanitize_for_log(" ".join(str(p) for p in parts)))
    except Exception:
        pass


def log_resolver_candidates(
    logger: logging.Logger,
    prefix: str,
    *,
    question: str,
    kind: str,
    required: bool,
    candidates: list[dict],
    selected: dict | None = None,
    level: int = logging.DEBUG,
) -> None:
    """Phase 0 item 5: log all retrieval candidates + selected one."""
    short: list[str] = []
    for cand in (candidates or [])[:8]:
        q = truncate_for_log(cand.get("question", ""), 60)
        s = cand.get("score", 0)
        r = truncate_for_log(cand.get("retrieval_reason", ""), 40)
        short.append(f"({q!r} s={s} {r})")
    extra: dict[str, Any] = {
        "question": question,
        "kind": kind,
        "required": required,
        "candidates": "[" + ", ".join(short) + "]",
    }
    if selected:
        extra["matched"] = selected.get("question", "")
        extra["score"] = selected.get("score", 0)
        extra["source"] = selected.get("source", "")
        extra["reason"] = selected.get("retrieval_reason", "")
    log_field_event(logger, "RESOLVER_CANDIDATES", prefix, level=level, **extra)
