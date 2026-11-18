"""ApplicationExplorer: navigate -> reveal -> inspect -> scan -> fill -> validate.

Reuses FormScanner / FormEngine / answering-policy. Read-only: fills form
controls in the live page (test/approved profile data, never submitted)
and stops at READY_FOR_SUBMISSION with ``submitted=False``. There is no
submit path in this module.
"""

from __future__ import annotations

import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import recon as _recon
from .artifacts import Timeline, ensure_job_dir, write_json, write_jsonl
from .failures import ExplorationFailure, classify_exception
from .redact import redact_url, sanitize_text
from . import iframe_scan as _frames
from .reveal import (
    click_and_settle,
    detect_reveal_pattern,
    find_apply_trigger,
    find_step_control,
    scroll_probe,
    wait_for_form_signal,
)
from .schema import diff_fields, field_record, question_record
from .safety import NoSubmitGuard


READY_FOR_SUBMISSION = "READY_FOR_SUBMISSION"


class DocumentScopeScanner:
    """Legacy alias kept for backward compatibility.

    The dialog-blind fallback now lives inside the shared production
    ``FormScanner`` (``_bulk_extract`` falls back to document scope when
    the dialog-scoped extraction is empty), so exploration uses the
    plain ``FormScanner`` and reads ``snapshot.scope`` for attribution.
    This shim is retained only so older imports keep working.
    """

    def __init__(self) -> None:
        self.used = False

    def scan(self, page, timing_ctx=None, hints=None):
        from apps.forms.scanner import FormScanner as _SharedScanner
        snapshot = _SharedScanner(timeout_ms=4000).scan(
            page, timing_ctx=timing_ctx, hints=hints)
        self.used = getattr(snapshot, "scope", "") == "dialog_fallback"
        return snapshot


@dataclass
class FlowResult:
    run_id: str
    provider: str
    job_id: int
    application_url: str
    failure: str = ExplorationFailure.OK.value
    failure_detail: str = ""
    form_visible_initially: bool = False
    reveal_required: bool = False
    reveal_strategy: str = ""
    trigger_text: str = ""
    time_to_form_ms: int | None = None
    final_url: str = ""
    redirect_chain: list[str] = field(default_factory=list)
    fields_detected: int = 0
    fields_filled: int = 0
    required_count: int = 0
    unresolved_required: int = 0
    unresolved_questions: list[str] = field(default_factory=list)
    conditional_delta: dict[str, Any] = field(default_factory=dict)
    steps_explored: int = 1
    validation_passed: bool = False
    submitted: bool = False
    stage: str = ""
    timings_ms: dict[str, int] = field(default_factory=dict)
    artifact_dir: str = ""

    def to_dict(self) -> dict[str, Any]:
        extra = {}
        if getattr(self, "fill_skipped", ""):
            extra["fill_skipped"] = self.fill_skipped  # type: ignore[attr-defined]
        if getattr(self, "scan_scope_adapter", False):
            extra["scan_scope_adapter"] = True
        return {
            "run_id": self.run_id, "provider": self.provider,
            **extra,
            "job_id": self.job_id, "application_url": self.application_url,
            "failure": self.failure, "failure_detail": self.failure_detail[:500],
            "form_visible_initially": self.form_visible_initially,
            "reveal_required": self.reveal_required,
            "reveal_strategy": self.reveal_strategy,
            "trigger_text": self.trigger_text[:120],
            "time_to_form_ms": self.time_to_form_ms,
            "final_url": self.final_url, "redirect_chain": self.redirect_chain,
            "fields_detected": self.fields_detected,
            "fields_filled": self.fields_filled,
            "required_count": self.required_count,
            "unresolved_required": self.unresolved_required,
            "unresolved_questions": self.unresolved_questions[:50],
            "conditional_delta": self.conditional_delta,
            "steps_explored": self.steps_explored,
            "validation_passed": self.validation_passed,
            "submitted": False, "stage": self.stage,
            "timings_ms": self.timings_ms, "artifact_dir": self.artifact_dir,
        }


class ApplicationExplorer:
    """Instrumented dry-run explorer over one live application URL."""

    def __init__(self, *, profile: dict, knowledge_path: str = "config/knowledge.json",
                 max_passes: int = 2, max_steps: int = 3,
                 navigation_timeout_ms: int = 30000) -> None:
        self.profile = profile
        self.knowledge_path = knowledge_path
        self.max_passes = max_passes
        self.max_steps = max(1, max_steps)
        self.navigation_timeout_ms = navigation_timeout_ms

    # -- public ------------------------------------------------------
    def explore(self, *, job, run_id: str, artifacts_root: Path,
                page_factory) -> FlowResult:
        started = time.monotonic()
        result = FlowResult(
            run_id=run_id, provider=str(job.provider), job_id=int(job.pk),
            application_url=str(job.application_url or job.canonical_url),
        )
        timeline = Timeline()
        job_dir = ensure_job_dir(artifacts_root, result.provider, result.job_id)
        result.artifact_dir = str(job_dir)
        timeline.log("EXPLORATION_STARTED", result.application_url[:200])

        network = _recon.NetworkTap()
        console = _recon.ConsoleTap()
        guard = NoSubmitGuard()

        try:
            with page_factory() as page:
                # Install transport-level protection before navigation.
                if not guard.install_context(page.context):
                    raise RuntimeError(
                        "Could not install NoSubmitGuard transport protection: "
                        f"{guard.transport_guard_error}"
                    )

                # Install in-page protection before site scripts execute
                # on subsequent documents, and on the current document.
                guard.install_page(page)

                installed = page.evaluate(
                    "Boolean(window.__jobagentExplorationGuard)"
                )
                if not installed:
                    raise RuntimeError(
                        "NoSubmitGuard script installation could not be verified"
                    )

                timeline.log(
                    "NO_SUBMIT_GUARD_INSTALLED",
                    "transport and page-script protection active"
                )

                network.attach(page)
                console.attach(page)

                self._navigate(page, result, timeline)
                self._recon_initial(page, result, timeline, job_dir)
                self._reveal(page, result, timeline, job_dir)
                self._scan_fill_steps(page, result, timeline, job_dir)
                self._finalize(page, result, timeline, job_dir)

        except Exception as exc:
            result.failure = classify_exception(exc).value
            result.failure_detail = (
                f"{type(exc).__name__}: {exc}"
            )[:500]
            timeline.log(result.failure, result.failure_detail)

            if not result.stage:
                result.stage = result.failure

        finally:
            timeline.log(
                "NO_SUBMIT_GUARD_REPORT",
                (
                    f"transport_installed={guard.transport_guard_installed}; "
                    f"blocked_requests={len(guard.blocked_requests)}; "
                    f"blocked_clicks={len(guard.blocked_clicks)}; "
                    f"submit_attempts={len(guard.submit_attempts)}"
                )
            )

            guard.uninstall()
        return result

    # -- stages ------------------------------------------------------
    def _navigate(self, page, result: FlowResult, timeline: Timeline) -> None:
        timeline.log("NAVIGATION_STARTED", result.application_url[:200])
        start = time.monotonic()
        chain: list[str] = [redact_url(result.application_url)[:300]]
        try:
            page.goto(result.application_url, wait_until="domcontentloaded",
                      timeout=self.navigation_timeout_ms)
            try:
                page.wait_for_timeout(1200)
            except Exception:
                pass
            final = ""
            try:
                final = redact_url(page.url or "")[:500]
            except Exception:
                pass
            result.final_url = final
            if final and final != chain[0]:
                chain.append(final)
            result.redirect_chain = chain
            result.timings_ms["navigation_ms"] = int((time.monotonic() - start) * 1000)
            timeline.log("NAVIGATION_COMPLETED", final[:200])
        except Exception as exc:
            result.timings_ms["navigation_ms"] = int((time.monotonic() - start) * 1000)
            timeline.log("NAVIGATION_FAILED", f"{type(exc).__name__}: {exc}"[:300])
            raise

    def _recon_initial(self, page, result: FlowResult, timeline: Timeline,
                       job_dir: Path) -> None:
        start = time.monotonic()
        title = ""
        try:
            title = sanitize_text(page.title() or "", limit=300)
        except Exception:
            pass
        counts = _recon.dom_counts(page)
        timing = _recon.navigation_timing(page)
        body_sample = _recon.page_text_sample(page, limit=1500)
        challenge = _recon.detect_challenge(title, body_sample)
        if challenge:
            timeline.log("CHALLENGE_DETECTED", f"term={challenge}")
        self._pending_challenge = challenge
        result.timings_ms["recon_ms"] = int((time.monotonic() - start) * 1000)
        timeline.log("PAGE_RECON_COMPLETED",
                     f"title={title[:80]} forms={counts.get('forms', '?')}")
        try:
            page.screenshot(path=str(job_dir / "screenshots" / "01_initial.png"),
                            full_page=False)
        except Exception as exc:
            timeline.log("SCREENSHOT_FAILED", f"initial: {type(exc).__name__}")
        # Persist raw recon pieces for the artifact writer.
        result.timings_ms.setdefault("placeholder", 0)
        self._pending_recon = {
            "title": title, "dom_counts": counts,
            "navigation_timing": timing,
            "a11y": _recon.accessibility_sample(page),
            "iframes": _recon.iframe_inventory(page),
            "hosts": self._host_sequence(result),
        }
        try:
            from .redact import scrub_pii
            html = page.content() or ""
            (job_dir / "dom" / "01_initial.html").write_text(
                scrub_pii(html[:500_000]), encoding="utf-8")
        except Exception as exc:
            timeline.log("DOM_CAPTURE_FAILED", f"initial: {type(exc).__name__}")
        del result.timings_ms["placeholder"]

    def _reveal(self, page, result: FlowResult, timeline: Timeline,
                job_dir: Path) -> None:
        start = time.monotonic()
        initial_fields = self._quick_scan(page)
        result.form_visible_initially = bool(initial_fields)
        trigger_text = ""
        clicked = False
        post_click_url = ""
        new_pages: list[str] = []
        if not initial_fields:
            timeline.log("FORM_NOT_FOUND", "no scannable form on landing page")
            trigger = find_apply_trigger(page)
            if trigger is None:
                result.reveal_strategy = detect_reveal_pattern(
                    form_visible_initially=False, trigger=None, clicked=False)
                result.reveal_required = False
                timeline.log("APPLY_TRIGGER_NOT_FOUND",
                             "no conservative Apply trigger; recording bare page")
                # Lazy-rendered forms mount on scroll — probe before giving up.
                scroll_probe(page)
                timeline.log("SCROLL_PROBE_COMPLETED", "rescan after scroll")
                self._pending_scrolled = True
            else:
                trigger_text = str(trigger.get("text", ""))[:120]
                timeline.log("APPLY_TRIGGER_FOUND", trigger_text)
                before_pages: set = set()
                try:
                    before_pages = set(page.context.pages or [])
                except Exception:
                    pass
                clicked = click_and_settle(trigger["locator"])
                timeline.log("APPLY_TRIGGER_CLICKED" if clicked else "APPLY_TRIGGER_CLICK_FAILED",
                             trigger_text)
                if clicked:
                    wait_for_form_signal(page)
                    try:
                        post_click_url = redact_url(self._safe_url(page))[:500]
                    except Exception:
                        pass
                    try:
                        for handle in (page.context.pages or []):
                            if handle not in before_pages:
                                try:
                                    new_pages.append(
                                        redact_url(handle.url or "")[:300])
                                except Exception:
                                    pass
                    except Exception:
                        pass
                    if post_click_url and post_click_url != result.final_url:
                        result.redirect_chain = result.redirect_chain + [post_click_url]
                        result.final_url = post_click_url
                    if new_pages:
                        timeline.log("POPUP_OPENED", "; ".join(new_pages)[:300])
        else:
            timeline.log("FORM_VISIBLE_INITIALLY", f"fields~{len(initial_fields)}")
        result.trigger_text = trigger_text
        result.reveal_required = bool(not initial_fields)
        result.reveal_strategy = detect_reveal_pattern(
            form_visible_initially=result.form_visible_initially,
            trigger={"text": trigger_text} if trigger_text else None,
            clicked=clicked)
        post_fields = self._quick_scan(page)
        if getattr(self, "_pending_scrolled", False) and post_fields and not trigger_text:
            from .reveal import detect_reveal_pattern as _drp
            result.reveal_strategy = _drp(
                form_visible_initially=False, trigger=None, clicked=False,
                scrolled=True, form_after_scroll=True)
            timeline.log("SCROLL_REVEAL", f"fields~{len(post_fields)}")
        self._pending_scrolled = False
        if post_fields:
            result.time_to_form_ms = int((time.monotonic() - start) * 1000)
            timeline.log("FORM_RENDERED", f"fields~{len(post_fields)}")
        else:
            result.failure = ExplorationFailure.FORM_NOT_FOUND.value
            result.failure_detail = (
                f"reveal={result.reveal_strategy} trigger={trigger_text[:80]}")
            timeline.log("FORM_REVEAL_FAILED", result.failure_detail)
        try:
            page.screenshot(path=str(job_dir / "screenshots" / "02_revealed.png"),
                            full_page=False)
        except Exception:
            pass
        try:
            from .redact import scrub_pii as _scrub2
            html = page.content() or ""
            (job_dir / "dom" / "02_revealed.html").write_text(
                _scrub2(html[:500_000]), encoding="utf-8")
        except Exception:
            pass
        # Fresh scanner snapshot for downstream stages (with the
        # document-scope fallback for dialog-blinded ATS pages).
        # Timed here: this IS the scan whose cost used to be lost
        # (scan_ms read 0 because _scan_fill_steps only measured a
        # no-op when the snapshot was already present).
        import time as _t_scan
        _scan_t0 = _t_scan.monotonic()
        try:
            from apps.forms.scanner import FormScanner as _FS
            snapshot = _FS(timeout_ms=3000).scan(page)
            if not (snapshot.fields or []):
                doc_fields = _frames.document_scan_fields(page)
                if doc_fields:
                    timeline.log("DIALOG_SCOPE_BLIND",
                                 f"dialog scan=0, document scan={len(doc_fields)}")
                    try:
                        from apps.forms.models import FormSnapshot as _Snap
                        import time as _t
                        snapshot = _Snap(fields=doc_fields,
                                         signature="doc-fallback",
                                         timestamp=_t.time())
                    except Exception:
                        pass
            self._pending_snapshot = snapshot
            try:
                result.timings_ms["scan_ms"] = int(
                    (_t_scan.monotonic() - _scan_t0) * 1000)
            except Exception:
                pass
        except Exception:
            self._pending_snapshot = None

    def _scan_fill_steps(self, page, result: FlowResult, timeline: Timeline,
                         job_dir: Path) -> None:
        from apps.forms.scanner import FormScanner
        from apps.forms.engine import FormEngine

        time.monotonic()
        timeline.log("FORM_SCAN_STARTED")
        snapshot = getattr(self, "_pending_snapshot", None)
        if snapshot is None:
            try:
                _scan_t0 = time.monotonic()
                snapshot = FormScanner(timeout_ms=4000).scan(page)
                if not (snapshot.fields or []):
                    doc_fields = _frames.document_scan_fields(page)
                    if doc_fields:
                        timeline.log("DIALOG_SCOPE_BLIND",
                                     f"dialog scan=0, document scan={len(doc_fields)}")
                        from apps.forms.models import FormSnapshot as _Snap2
                        import time as _t2
                        snapshot = _Snap2(fields=doc_fields,
                                          signature="doc-fallback",
                                          timestamp=_t2.time())
            except Exception as exc:
                result.failure = classify_exception(exc).value
                result.failure_detail = f"scan: {exc}"[:300]
                timeline.log(result.failure, result.failure_detail)
                return
            # Only measure here when we actually scanned; otherwise the
            # reveal-stage scan cost (recorded in _reveal) stands.
            result.timings_ms["scan_ms"] = int(
                (time.monotonic() - _scan_t0) * 1000)
        before_fields = list(snapshot.fields or [])
        timeline.log("FORM_SCAN_COMPLETED", f"FIELDS_FOUND={len(before_fields)}")
        # Frame inventory is always recorded (iframe/shadow-DOM evidence).
        try:
            self._pending_frames = _frames.frame_inventory(page)
        except Exception:
            self._pending_frames = []
        iframe_fields: list = []
        iframe_host = ""
        if not before_fields:
            # Main page has no scannable form — inspect frames before
            # declaring FORM_NOT_FOUND (custom career frontends embed the
            # ATS application in an iframe).
            try:
                target = _frames.richest_form_frame(page)
            except Exception:
                target = None
            if target is not None:
                try:
                    iframe_host = redact_url(target.url or "")[:300]
                except Exception:
                    pass
                timeline.log("IFRAME_FORM_DETECTED",
                             f"controls>0 host={(iframe_host or '')[:120]}")
                iframe_fields = _frames.scan_frame_fields(target)
                timeline.log("IFRAME_SCAN_COMPLETED",
                             f"FIELDS_FOUND={len(iframe_fields)}")
            if iframe_fields:
                self._pending_prefill = [field_record(f, index=i)
                                         for i, f in enumerate(iframe_fields)]
                self._pending_questions = self._ontology_rows(iframe_fields)
                self._pending_unresolved = [
                    q["question"] for q in self._pending_questions
                    if q.get("required") and q.get("unresolved")]
                # Phase 1: fill the iframe-hosted form with the shared
                # engine in frame scope (approved profile data, no
                # submit — the engine has no submit path). Challenge
                # frames can never arrive here: richest_form_frame
                # excludes them by URL classification.
                frame_filled = 0
                frame_fill_error = ""
                try:
                    from apps.forms.engine import FormEngine as _FE
                    _engine = _FE(profile=self.profile,
                                  knowledge_path=self.knowledge_path,
                                  max_passes=self.max_passes)
                    _t_fill = time.monotonic()
                    _outcome = _engine.process(page, scope=target)
                    frame_filled = int(_outcome.result.filled or 0)
                    result.timings_ms["fill_ms"] = int(
                        (time.monotonic() - _t_fill) * 1000)
                    timeline.log("IFRAME_FILL_COMPLETED",
                                 f"filled={frame_filled}")
                    try:
                        _after = _frames.scan_frame_fields(target)
                        if _after:
                            iframe_fields = _after
                    except Exception:
                        pass
                except Exception as exc:
                    frame_fill_error = (
                        f"{type(exc).__name__}: {exc}")[:200]
                    timeline.log("IFRAME_FILL_FAILED", frame_fill_error)
                self._pending_postfill = [field_record(f, index=i)
                                          for i, f in enumerate(iframe_fields)]
                self._pending_uploads = [
                    f for f in self._pending_prefill
                    if f.get("control_type") == "file"]
                self._pending_steps = []
                self._pending_validation = {"error_count": 0, "errors": [],
                                            "note": "iframe frame-scope fill; "
                                            "no submit path exercised"}
                self._pending_conditional = {"before_count": 0,
                                             "after_count": len(iframe_fields),
                                             "appeared": [], "disappeared": []}
                result.fields_detected = len(iframe_fields)
                result.fields_filled = frame_filled
                result.required_count = sum(
                    1 for f in iframe_fields if f.required)
                result.unresolved_required = len(self._pending_unresolved)
                result.unresolved_questions = self._pending_unresolved[:50]
                result.conditional_delta = self._pending_conditional
                result.stage = "FORM_IN_IFRAME"
                if frame_filled > 0 and result.failure in (
                        ExplorationFailure.OK.value,
                        ExplorationFailure.FORM_NOT_FOUND.value):
                    # The form was found (in-frame) and filled; the
                    # earlier main-page FORM_NOT_FOUND no longer applies.
                    result.failure = ExplorationFailure.OK.value
                    result.failure_detail = ""
                if frame_fill_error and not frame_filled:
                    result.fill_skipped = "iframe_fill_failed"  # type: ignore[attr-defined]
                    if result.failure in (
                            ExplorationFailure.OK.value,
                            ExplorationFailure.FORM_NOT_FOUND.value):
                        result.failure = (
                            ExplorationFailure.UNSUPPORTED_CONTROL.value)
                        result.failure_detail = (
                            "form lives in embedded iframe "
                            f"({iframe_host[:120]}); frame fill failed: "
                            f"{frame_fill_error}")
                    timeline.log("FILL_SKIPPED",
                                 f"iframe_fill_failed: {frame_fill_error}")
                try:
                    page.screenshot(
                        path=str(job_dir / "screenshots" / "03_final.png"),
                        full_page=False)
                except Exception:
                    pass
                return
            challenge = getattr(self, "_pending_challenge", "")
            if challenge:
                result.failure = ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
                result.failure_detail = (
                    f"anti-bot/security challenge on page (term={challenge}); "
                    "no interaction attempted")
                timeline.log("CHALLENGE_RECORDED", result.failure_detail[:200])
            elif result.failure == ExplorationFailure.OK.value:
                result.failure = ExplorationFailure.FORM_NOT_FOUND.value
                result.failure_detail = "scanner returned zero fields"
            return

        # Field + question schema (pre-fill).
        self._pending_prefill = [field_record(f, index=i)
                                 for i, f in enumerate(before_fields)]
        self._pending_questions = self._ontology_rows(before_fields)
        unresolved = [q["question"] for q in self._pending_questions
                      if q.get("required") and q.get("unresolved")]
        self._pending_unresolved = unresolved

        # Fill via the existing engine (approved profile data, no submit).
        # When dialog scoping blinds the shared scanner but the document
        # holds fields, swap in the document-scope scan adapter so the
        # SAME resolver/executor/validator pipeline is exercised.
        t1 = time.monotonic()
        timeline.log("FILL_STARTED", f"fields={len(before_fields)}")
        filled = 0
        scope_adapter = False
        try:
            engine = FormEngine(profile=self.profile,
                                knowledge_path=self.knowledge_path,
                                max_passes=self.max_passes)
            # The shared FormScanner now falls back to document scope
            # internally when the dialog scope is blind; attribute via
            # the snapshot scope marker instead of swapping scanners.
            outcome = engine.process(page)
            try:
                _scope_used = getattr(
                    outcome.result.snapshot, "scope", "") or ""
            except Exception:
                _scope_used = ""
            if _scope_used == "dialog_fallback":
                scope_adapter = True
                timeline.log("SCAN_SCOPE_ADAPTER",
                             "dialog-blind: document scope for engine run")
            filled = int(outcome.result.filled or 0)
            after_fields = list(outcome.result.snapshot.fields or [])
            if scope_adapter and not after_fields:
                # Engine-internal rescans may still be dialog-scoped;
                # verify the AFTER state at document scope.
                after_fields = _frames.document_scan_fields(page)
                timeline.log("POST_FILL_DOC_RESCAN",
                             f"fields={len(after_fields)}")
            timeline.log("FILL_COMPLETED", f"filled={filled}")
            if scope_adapter:
                result.scan_scope_adapter = True  # type: ignore[attr-defined]
        except Exception as exc:
            result.failure = classify_exception(exc).value
            result.failure_detail = f"fill: {type(exc).__name__}: {exc}"[:300]
            timeline.log("FILL_FAILED", result.failure_detail)
            after_fields = before_fields
        result.timings_ms["fill_ms"] = int((time.monotonic() - t1) * 1000)
        result.fields_detected = len(after_fields)
        result.fields_filled = filled
        result.required_count = sum(1 for f in after_fields if f.required)
        self._pending_postfill = [field_record(f, index=i)
                                  for i, f in enumerate(after_fields)]
        result.conditional_delta = diff_fields(before_fields, after_fields)
        if result.conditional_delta.get("appeared"):
            timeline.log("CONDITIONAL_FIELD_APPEARED",
                         f"{len(result.conditional_delta['appeared'])} new fields")
        result.unresolved_questions = unresolved
        result.unresolved_required = len(unresolved)

        # Upload inventory (detect only — never set files on live sites).
        self._pending_uploads = self._upload_inventory(page)
        if self._pending_uploads:
            timeline.log("UPLOAD_CONTROLS_FOUND",
                         f"{len(self._pending_uploads)} file inputs")

        # Multi-step: conservative Next/Continue clicks, never final submit.
        self._pending_steps: list[dict] = []
        steps = 1
        for _ in range(self.max_steps - 1):
            control = find_step_control(page, direction="next")
            if control is None:
                break
            timeline.log("NEXT_CLICKED", str(control.get("text", ""))[:80])
            if not click_and_settle(control["locator"]):
                result.failure = ExplorationFailure.MULTI_STEP_NAVIGATION_FAILED.value
                result.failure_detail = "next control click failed"
                timeline.log(result.failure, result.failure_detail)
                break
            steps += 1
            try:
                step_snapshot = FormScanner(timeout_ms=3000).scan(page)
                step_fields = step_snapshot.fields or []
            except Exception:
                step_fields = []
            self._pending_steps.append({
                "step": steps,
                "url": redact_url(self._safe_url(page))[:500],
                "fields": len(step_fields),
            })
            timeline.log("STEP_REACHED", f"step={steps} fields={len(step_fields)}")
        result.steps_explored = steps

        # Validation signals (passive + reportValidity text, no destructive acts).
        t2 = time.monotonic()
        self._pending_validation = _recon.validation_signals(page)
        try:
            msg = page.evaluate(
                """() => { const el = document.querySelector(
                  'input:invalid,textarea:invalid,select:invalid');
                  return el ? (el.validationMessage||'').slice(0,300) : ''; }""")
            if msg:
                self._pending_validation.setdefault("browser_message", msg[:300])
        except Exception:
            pass
        result.timings_ms["validation_ms"] = int((time.monotonic() - t2) * 1000)
        timeline.log("VALIDATION_CAPTURED",
                     f"errors={self._pending_validation.get('error_count', 0)}")
        try:
            page.screenshot(path=str(job_dir / "screenshots" / "03_final.png"),
                            full_page=False)
        except Exception:
            pass

    def _finalize(self, page, result: FlowResult, timeline: Timeline,
                  job_dir: Path) -> None:
        try:
            from .redact import scrub_pii as _scrub3
            html = page.content() or ""
            (job_dir / "dom" / "03_final.html").write_text(
                _scrub3(html[:500_000]), encoding="utf-8")
        except Exception:
            pass
        if (result.failure == ExplorationFailure.OK.value
                and result.fields_detected > 0):
            result.stage = READY_FOR_SUBMISSION
            result.validation_passed = (result.unresolved_required == 0)
            timeline.log(READY_FOR_SUBMISSION, "SUBMISSION_SKIPPED")
            timeline.log("SUBMISSION_SKIPPED", "submitted=false (exploration mode)")
        elif not result.stage:
            result.stage = result.failure or "UNKNOWN"
        result.submitted = False

    # -- artifact writing -------------------------------------------
    def _write_artifacts(self, job, result: FlowResult, timeline: Timeline,
                         job_dir: Path, *, network, console) -> None:
        meta = {
            "run_id": result.run_id, "provider": result.provider,
            "job_id": result.job_id,
            "company": str(getattr(job, "company", ""))[:200],
            "title": str(getattr(job, "title", ""))[:300],
            "application_url": result.application_url,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        write_json(job_dir / "metadata.json", meta)
        write_json(job_dir / "navigation.json", {
            **meta,
            "initial_url": redact_url(result.application_url)[:500],
            "final_url": result.final_url,
            "redirect_chain": result.redirect_chain,
            "navigation_timing": (getattr(self, "_pending_recon", {}) or {}).get(
                "navigation_timing", {}),
        })
        write_json(job_dir / "forms" / "fields_prefill.json",
                   getattr(self, "_pending_prefill", []))
        write_json(job_dir / "forms" / "fields_postfill.json",
                   getattr(self, "_pending_postfill", []))
        write_jsonl(job_dir / "forms" / "questions.jsonl",
                     getattr(self, "_pending_questions", []))
        write_json(job_dir / "forms" / "conditional.json",
                   result.conditional_delta or {})
        write_json(job_dir / "forms" / "uploads.json",
                   getattr(self, "_pending_uploads", []))
        write_json(job_dir / "forms" / "steps.json",
                   getattr(self, "_pending_steps", []))
        write_json(job_dir / "forms" / "validation.json",
                   getattr(self, "_pending_validation", {}))
        write_json(job_dir / "recon.json",
                   getattr(self, "_pending_recon", {}))
        write_json(job_dir / "forms" / "frames.json",
                   getattr(self, "_pending_frames", []))
        write_jsonl(job_dir / "network.jsonl",
                     [{"type": "request", **r} for r in network.requests] + [
                         {"type": "response", **r} for r in network.responses])
        write_jsonl(job_dir / "console.jsonl", console.entries)
        (job_dir / "timeline.jsonl").write_text(
            timeline.to_jsonl(), encoding="utf-8")
        write_json(job_dir / "result.json", result.to_dict())
        # Scrub per-flow caches.
        for attr in ("_pending_prefill", "_pending_postfill",
                     "_pending_questions", "_pending_unresolved",
                     "_pending_uploads", "_pending_steps",
                     "_pending_validation", "_pending_recon",
                     "_pending_snapshot", "_pending_frames",
                     "_pending_conditional", "_pending_challenge"):
            try:
                delattr(self, attr)
            except Exception:
                pass

    # -- small helpers -----------------------------------------------
    @staticmethod
    def _ontology_rows(fields: list) -> list[dict]:
        from apps.knowledge.answering_policy import classify_answer_mode

        rows: list[dict] = []
        for f in fields:
            mode, reason = classify_answer_mode(
                f.question, field_kind=getattr(f.kind, "value", ""),
                required=f.required)
            matched = mode.value in ("AUTO_FILL", "VERIFY", "JOB_CONTEXT")
            rows.append(question_record(f, ontology={
                "matched": matched,
                "canonical_concept": f.canonical,
                "alias_used": "", "answer_source": "",
                "answer_mode": mode.value, "answer_reason": reason,
                "unresolved": (not matched)}))
        return rows

    def _quick_scan(self, page) -> list:
        try:
            from apps.forms.scanner import FormScanner
            fields = list(FormScanner(timeout_ms=2500).scan(page).fields or [])
        except Exception:
            fields = []
        if not fields:
            # Dialog scoping may blind the scan on plain ATS pages;
            # fall back to document scope (same normalize path).
            try:
                fields = _frames.document_scan_fields(page)
            except Exception:
                pass
        return fields

    def _upload_inventory(self, page) -> list[dict[str, Any]]:
        try:
            nodes = page.locator("input[type='file']")
            count = min(nodes.count(), 10)
        except Exception:
            return []
        items: list[dict[str, Any]] = []
        for i in range(count):
            node = nodes.nth(i)
            try:
                visible = node.is_visible()
            except Exception:
                visible = False
            record = {"index": i, "visible": visible}
            for attr in ("accept", "name", "id", "aria-label", "required"):
                try:
                    value = node.get_attribute(attr)
                    if value:
                        record[attr] = str(value)[:200]
                except Exception:
                    continue
            try:
                label = (node.locator(
                    "xpath=ancestor::label[1]").first.inner_text()
                    if node.locator(
                        "xpath=ancestor::label[1]").first.count() else "")
                if label:
                    record["label"] = sanitize_text(label, limit=200)
            except Exception:
                pass
            items.append(record)
        return items

    def _host_sequence(self, result: FlowResult) -> list[str]:
        hosts: list[str] = []
        try:
            from urllib.parse import urlparse
            for url in result.redirect_chain + [result.final_url]:
                host = urlparse(url).netloc.lower()
                if host and host not in hosts:
                    hosts.append(host)
        except Exception:
            pass
        return hosts

    def _safe_url(self, page) -> str:
        try:
            return page.url or ""
        except Exception:
            return ""

    def _traceback(self) -> str:
        return traceback.format_exc(limit=3)[-1500:]
