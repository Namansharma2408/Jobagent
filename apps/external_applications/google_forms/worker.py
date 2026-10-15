"""Independent Google Forms worker.

Polls the durable external-application queue, fills and submits
forms in its own browser context, and records the outcome. The
LinkedIn workflow never waits on this.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from django.db import close_old_connections
from django.utils import timezone
from apps.applications.services import _run_db_operation as _orm

from apps.core.config import settings
from apps.core.logging import get_logger
from apps.external_applications.detector import GOOGLE_FORMS
from apps.external_applications.models import ExternalApplication
from apps.external_applications.queue import (
    claim_pending,
    mark_failed,
    mark_skipped,
    mark_submitted,
)

logger = get_logger(__name__)


def _load_profile() -> dict[str, Any]:
    path = Path("config") / "profile.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _metric_increment(name: str, value: int = 1) -> None:
    try:
        from apps.observability.metrics import get_metrics_collector

        get_metrics_collector().increment(name, value)
    except Exception:
        pass


def _metric_record(name: str, value: float) -> None:
    try:
        from apps.observability.metrics import get_metrics_collector

        get_metrics_collector().record(name, value)
    except Exception:
        pass


def process_item(page, item: ExternalApplication) -> None:
    """Process one claimed queue item with an open Playwright page."""
    from apps.external_applications.google_forms.extractor import (
        extract_fields,
    )
    from apps.external_applications.google_forms.resolver import (
        resolve_answers,
        resolve_resume_path,
    )
    from apps.external_applications.google_forms.submitter import (
        fill_form,
        submit_form,
        validate_required,
        verify_submission,
    )

    started = time.monotonic()
    _metric_increment("google_forms_processed")

    logger.info(
        f"[GoogleForms] Processing application_id={item.id} "
        f"url={item.application_url[:80]}"
    )

    timeout = settings.google_forms_timeout_ms
    try:
        page.goto(
            item.application_url,
            wait_until="domcontentloaded",
            timeout=timeout,
        )
    except Exception as exc:
        raise RuntimeError(f"navigation failed: {type(exc).__name__}") from exc

    try:
        # Condition-based readiness beats a blind sleep; fall back to
        # one camera-paced transition delay when the form never
        # signals readiness.
        page.wait_for_selector("form", state="attached", timeout=timeout)
    except Exception:
        try:
            from apps.pacing.controller import (
                PacingAction,
                PacingController,
            )

            PacingController().wait("google_forms", PacingAction.FORM_NAVIGATION)
        except Exception:
            pass

    fields = extract_fields(page)
    logger.info(
        f"[GoogleForms] Fields detected={len(fields)} "
        f"application_id={item.id}"
    )
    _metric_record("google_forms_fields_detected", len(fields))

    if not fields:
        raise RuntimeError("no form fields detected (closed or changed)")

    profile = _load_profile()
    resume = resolve_resume_path(
        profile, settings.google_forms_resume_path
    )

    needs_file = any(
        f.get("type") == "file" and f.get("required")
        for f in fields
    )
    if needs_file and resume is None:
        _orm(
            lambda: mark_failed(
                item,
                error="required resume file missing",
                retryable=False,
                max_attempts=settings.google_forms_max_attempts,
            )
        )
        logger.error(
            f"[GoogleForms] Failed application_id={item.id} "
            f'reason="required resume file missing"'
        )
        _metric_increment("google_forms_failed")
        return

    fields = _materialize_file_answers(fields, resume)

    resolved, unresolved = _orm(
        lambda: resolve_answers(
            fields,
            profile=profile,
            resume_path=str(resume) if resume else "",
        )
    )

    if unresolved:
        _metric_increment("google_forms_unresolved_required")
        logger.warning(
            f"[GoogleForms] Unresolved fields application_id={item.id} "
            f"fields={unresolved[:5]}"
        )

    combined = list(resolved)
    for raw in _unresolved_raw(fields, resolved):
        field_item = dict(raw)
        field_item.setdefault("resolved_answer", None)
        combined.append(field_item)

    missing = validate_required(combined)

    if missing:
        _orm(
            lambda: mark_failed(
                item,
                error=f"unresolved required field(s): {', '.join(missing)[:500]}",
                retryable=False,
                max_attempts=settings.google_forms_max_attempts,
            )
        )
        logger.error(
            f"[GoogleForms] Failed application_id={item.id} "
            f'reason="unresolved required field"'
        )
        _metric_increment("google_forms_failed")
        return

    stats = fill_form(page, resolved)

    logger.info(
        f"[GoogleForms] Filled={stats['filled']} "
        f"failed={stats['failed']} application_id={item.id}"
    )

    logger.info(
        f"[GoogleForms] Submit attempt application_id={item.id}"
    )
    _metric_increment("google_forms_submit_attempts")

    if not submit_form(page):
        raise RuntimeError("submit control not found")

    verification = verify_submission(page)
    if verification.get("ok"):
        _orm(
            lambda: mark_submitted(
                item,
                confirmation=verification.get("confirmation_text", ""),
                extra={"final_url": verification.get("url", "")},
            )
        )
        elapsed = time.monotonic() - started
        _metric_increment("google_forms_submitted")
        _metric_record("google_forms_processing_time_seconds", elapsed)
        logger.info(
            f"[GoogleForms] Submitted application_id={item.id}"
        )
        return

    raise RuntimeError(
        verification.get("error", "submission not verified")
    )


def _materialize_file_answers(
    fields: list[dict[str, Any]], resume
) -> list[dict[str, Any]]:
    out = []
    for f in fields:
        item = dict(f)
        if item.get("type") == "file" and resume is not None:
            item["resolved_answer"] = str(resume)
        out.append(item)
    return out


def _unresolved_raw(fields, resolved):
    resolved_ids = {
        (f.get("question"), f.get("dom_idx")) for f in resolved
    }
    return [
        f
        for f in fields
        if (f.get("question"), f.get("dom_idx")) not in resolved_ids
    ]


def _is_retryable(exc: Exception) -> bool:
    message = str(exc).lower()
    transient = (
        "timeout",
        "navigation failed",
        "net::",
        "target closed",
        "has been closed",
        "context",
        "submit control not found",
    )
    return any(token in message for token in transient)


def _handle_error(item: ExternalApplication, exc: Exception) -> None:
    logger.error(
        f"[GoogleForms] Failed item id={item.id} "
        f"attempt={item.attempts}: {type(exc).__name__}: {exc}"
    )
    _metric_increment("google_forms_failed")
    _metric_increment("google_forms_retries", 1 if _is_retryable(exc) else 0)
    _orm(
        lambda: mark_failed(
            item,
            error=f"{type(exc).__name__}: {exc}",
            retryable=_is_retryable(exc),
            max_attempts=settings.google_forms_max_attempts,
        )
    )


def run_worker(stop_event, index: int) -> None:
    """One worker thread: own Playwright sync instance + persistent context."""
    from playwright.sync_api import sync_playwright

    close_old_connections()
    pw = sync_playwright().start()
    ctx = pw.chromium.launch_persistent_context(
        user_data_dir=str(
            Path(settings.google_forms_profile_dir) / f"worker_{index}"
        ),
        headless=settings.google_forms_headless,
        viewport={"width": 1440, "height": 1000},
    )
    try:
        while not stop_event.is_set():
            try:
                claimed = _claim_one()
            except Exception as exc:
                logger.error(
                    f"[GoogleForms] claim error: "
                    f"{type(exc).__name__}: {exc}"
                )
                claimed = []

            if not claimed:
                close_old_connections()
                stop_event.wait(settings.google_forms_poll_seconds)
                continue

            for item in claimed:
                try:
                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                    process_item(page, item)
                except Exception as exc:
                    try:
                        _handle_error(item, exc)
                    except Exception:
                        pass
                finally:
                    close_old_connections()
    finally:
        try:
            ctx.close()
        except Exception:
            pass
        try:
            pw.stop()
        except Exception:
            pass


def _claim_one() -> list[ExternalApplication]:
    return _orm(lambda: claim_pending(GOOGLE_FORMS, limit=1))


def run(stop_event, workers: int | None = None) -> None:
    """Run the worker pool until stop_event is set."""
    workers = workers if workers is not None else settings.google_forms_workers
    workers = max(1, workers)

    if workers == 1:
        run_worker(stop_event, 0)
        return

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(run_worker, stop_event, index)
            for index in range(workers)
        ]
        for future in futures:
            future.result()


def run_once(workers: int | None = None) -> int:
    """Process all currently-claimable items once. Returns count handled."""
    close_old_connections()
    return _run_once_with_browser()


def _run_once_with_browser() -> int:
    from playwright.sync_api import sync_playwright

    count = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=settings.google_forms_headless
        )
        try:
            context = browser.new_context()
            for _ in range(1000):
                claimed = _orm(lambda: claim_pending(GOOGLE_FORMS, limit=1))
                if not claimed:
                    break
                for item in claimed:
                    try:
                        page = context.new_page()
                        process_item(page, item)
                        page.close()
                        count += 1
                    except Exception as exc:
                        _handle_error(item, exc)
                        count += 1
            return count
        finally:
            browser.close()
