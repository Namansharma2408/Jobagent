from __future__ import annotations

import re
import time
from pathlib import Path
import uuid
from dataclasses import dataclass
from typing import Callable

from apps.browser.detector import (
    detect_state,
    has_application_fields,
    is_review_page,
    is_submitted,
)

from apps.applications.easy_apply import (
    click_easy_apply,
    find_next_button,
    find_review_button,
    find_submit_button,
    is_easy_apply_dialog_open,
    get_open_dialog,
)

from apps.forms.engine import FormEngine

from apps.jobboards.remote_filter import RemoteOnlyRejection

from apps.browser.state import WorkflowState

from apps.core.logging import get_logger
from apps.applications.intelligence.integration import (
    get_application_intelligence,
)
from apps.applications.services import (
    _run_db_operation,
    request_user_answer,
)


# ============================================================
# Result
# ============================================================


@dataclass
class ApplicationResult:
    status: str
    note: str = ""
    application_url: str = ""
    external_url: str = ""


# ============================================================
# Application Agent
# ============================================================


class DeterministicApplicationAgent:
    """
    High-level application workflow controller.

    This class is responsible only for:

        JOB_DETAILS
            ↓
        EASY APPLY
            ↓
        APPLICATION_FORM
            ↓
        REVIEW
            ↓
        SUBMITTED

    All form-specific intelligence is delegated to FormEngine.
    """

    def __init__(
        self,
        page,
        profile,
        auto_submit: bool = False,
        external_applications: bool = False,
        max_steps: int = 20,
        knowledge_path: str = "config/knowledge.json",
        ollama_model: str = "gpt-oss:20b",
        application_id: int | None = None,
        send_hitl_notifications: bool = True,
    ):
        self.page = page
        self.profile = profile
        self.auto_submit = auto_submit
        self.external_applications = external_applications
        self.max_steps = max_steps

        # Django Application primary key only.
        # This must be an integer, never a LinkedIn job ID/string.
        self.application_id = (
            int(application_id) if application_id is not None else None
        )
        self.send_hitl_notifications = bool(send_hitl_notifications)

        self.form_engine = FormEngine(
            profile=self.profile,
            knowledge_path=knowledge_path,
            ollama_model=ollama_model,
        )
        self.intelligence = get_application_intelligence()
        self.intel_context = None
        self.knowledge_path = knowledge_path
        self.ollama_model = ollama_model
        self.logger = get_logger(__name__)

        # Phase 2: initialize the state machine explicitly. These were
        # previously set only on some code paths, so _transition_state /
        # _update_state / _handle_job_details raised AttributeError on
        # fresh agents (11 test failures + latent runtime crashes).
        self.state = WorkflowState.JOB_DETAILS
        self.previous_state = WorkflowState.JOB_DETAILS
        self.easy_apply_open = False


    # ========================================================
    # Result helper
    # ========================================================

    def _result(
        self,
        status: str,
        note: str = "",
    ) -> ApplicationResult:

        return ApplicationResult(
            status=status,
            note=note,
            application_url=self.page.url,
        )

    # ========================================================
    # Main entry point
    # ========================================================

    def run(
        self,
        job,
    ) -> ApplicationResult:

        self._reset()

        # Store job info for intelligence
        self._current_job_id = getattr(job, 'id', '') or getattr(job, 'url', '') or str(uuid.uuid4())
        self._current_company = getattr(job, 'company', '') or ''
        self._current_role_category = getattr(job, 'role_category', None)

        print(
            "[agent] Opening: "
            f"{getattr(job, 'title', 'Unknown job')}"
            " | "
            f"{getattr(job, 'company', '') or ''}"
        )

        # ----------------------------------------------------
        # Open job
        # ----------------------------------------------------

        try:

            self.page.goto(
                job.url,
                wait_until="domcontentloaded",
                timeout=30_000,
            )

            # Phase 5 item 30: readiness poll instead of a fixed
            # 1.5s sleep. Proceed as soon as the job title or an
            # Apply control is observable; time out with a clear
            # failure instead of racing the render.
            import time as _time

            _ready_deadline = _time.monotonic() + 8.0
            while _time.monotonic() < _ready_deadline:
                try:
                    url_ok = "linkedin.com/jobs" in (self.page.url or "")
                    has_heading = (
                        self.page.locator("h1, h2").count() > 0
                    )
                    if url_ok and has_heading:
                        break
                except Exception:
                    break
                try:
                    self.page.wait_for_timeout(250)
                except Exception:
                    break

        except Exception as exc:

            # Phase 5 item 32: classify network failures explicitly.
            _msg = f"{type(exc).__name__}: {exc}"
            if any(
                token in _msg
                for token in (
                    "ERR_INTERNET_DISCONNECTED",
                    "ERR_NETWORK_CHANGED",
                    "ERR_QUIC_PROTOCOL_ERROR",
                    "ERR_NAME_NOT_RESOLVED",
                    "ERR_CONNECTION_RESET",
                    "ERR_CONNECTION_TIMED_OUT",
                    "net::",
                )
            ):
                try:
                    self.logger.error(
                        "CODE=NETWORK_UNAVAILABLE Could not open job: %s",
                        _msg,
                    )
                except Exception:
                    pass
                return self._result(
                    "failed",
                    f"CODE=NETWORK_UNAVAILABLE Could not open job: {_msg}",
                )
            return self._result(
                "failed",
                (
                    "Could not open job: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

        # ----------------------------------------------------
        # Per-job resume (tailored when the fit is good enough;
        # otherwise the freshly compiled master). Never blocks.
        # ----------------------------------------------------
        self._current_job = job
        self.resume_choice = None

        # ----------------------------------------------------
        # State machine
        # ----------------------------------------------------

        for step in range(
            1,
            self.max_steps + 1,
        ):

            try:

                self._update_state()

            except Exception as exc:

                print(
                    "[agent] State detection failed: "
                    f"{type(exc).__name__}: {exc}"
                )

                result = self._result(
                    "failed",
                    (
                        "State detection failed: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )
                self._record_intelligence_outcome(result)
                return result

            print(
                f"[agent] step {step}/"
                f"{self.max_steps} "
                f"state={self.state.value} "
                f"url={self.page.url}"
            )

            try:

                # ==========================================
                # SECURITY
                # ==========================================

                if (
                    self.state
                    == WorkflowState.SECURITY_CHALLENGE
                ):

                    result = self._result(
                        "security_challenge",
                        "Security challenge detected.",
                    )
                    self._record_intelligence_outcome(result)
                    return result

                # ==========================================
                # SUBMITTED
                # ==========================================

                if (
                    self.state
                    == WorkflowState.SUBMITTED
                ):

                    result = self._result(
                        "applied",
                        "Application submission confirmed.",
                    )
                    self._record_intelligence_outcome(result)
                    return result

                # ==========================================
                # JOB DETAILS
                # ==========================================

                if (
                    self.state
                    == WorkflowState.JOB_DETAILS
                ):

                    result = (
                        self._handle_job_details()
                    )

                    if result is not None:
                        return result

                    continue

                # ==========================================
                # FORM
                # ==========================================

                if (
                    self.state
                    == WorkflowState.APPLICATION_FORM
                ):

                    result = self._handle_form()


                    if result is not None:
                        return result

                    continue

                # ==========================================
                # REVIEW
                # ==========================================

                if (
                    self.state
                    == WorkflowState.REVIEW
                ):

                    return self._handle_review()

                # ==========================================
                # UNKNOWN
                # ==========================================

                return self._result(
                    "needs_review",
                    (
                        "Unhandled application state: "
                        f"{self.state.value}"
                    ),
                )

            except Exception as exc:
                import traceback

                print(
                    "[agent] Exception: "
                    f"{type(exc).__name__}: {exc}"
                )

                traceback.print_exc()

                result = self._result(
                    "failed",
                    (
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    ),
                )
                self._record_intelligence_outcome(result)
                return result

        result = self._result(
            "skipped",
            (
                "Maximum agent steps reached "
                f"({self.max_steps})."
            ),
        )
        self._record_intelligence_outcome(result)
        return result

    # ========================================================
    # Selective application helpers
    # ========================================================

    _ERROR_SELECTORS = (
        ".artdeco-inline-feedback--error",
        "[data-test-form-element-error-messages]",
        ".fb-dash-form-element-error",
        "[role='alert']",
    )

    @staticmethod
    def _field_is_empty(field) -> bool:
        kind = getattr(getattr(field, "kind", None), "value", "")
        if kind in {"radio", "checkbox"}:
            if getattr(field, "checked", False):
                return False
            return not any(getattr(o, "selected", False) for o in (getattr(field, "options", None) or []))
        value = str(getattr(field, "value", "") or "").strip()
        if kind in {"select", "combobox"} and value.lower().startswith(("select", "choose", "--")):
            return True
        return not value

    def _treat_as_required(self, field) -> bool:
        """Required as far as the plan gate is concerned.

        LinkedIn's current Easy Apply markup does not mark required radio
        groups and dropdowns (observed 2026-11-28: "Are you comfortable
        commuting to this job's location?" scanned as optional, then
        Review refused to advance). Every LinkedIn screening choice is
        required unless its label says optional.
        """
        if getattr(field, "required", False):
            return True
        kind = getattr(getattr(field, "kind", None), "value", "")
        if kind not in {"radio", "select", "combobox"}:
            return False
        if "optional" in str(getattr(field, "question", "") or "").lower():
            return False
        try:
            url = str(getattr(self.page, "url", "") or "")
        except Exception:
            url = ""
        return "linkedin.com" in url

    def _plan_unanswerable(self, snapshot) -> list:
        """Required empty fields the pipeline cannot answer (nothing typed)."""
        runner = self.form_engine.runner
        blocked = []
        for field in getattr(snapshot, "fields", []) or []:
            if not self._treat_as_required(field) or not self._field_is_empty(field):
                continue
            try:
                resolution = runner._resolve_with_pipeline(field)
            except Exception:
                resolution = None
            if resolution is None or resolution.answer is None:
                blocked.append(field)
        return blocked

    def _ask_human(self, fields) -> list[str]:
        """Send every given field to HITL in one batch (deduplicated)."""
        asked: list[str] = []
        seen: set[str] = set()
        for field in fields:
            question_text = (getattr(field, "question", "") or "").strip()
            key = " ".join(question_text.lower().split())
            if not question_text or key in seen:
                continue
            seen.add(key)
            answer_type, options_list = _hitl_answer_shape(field)
            try:
                pending_question = request_user_answer(
                    application_id=self.application_id,
                    question_token=_new_question_token(),
                    question_text=question_text,
                    answer_type=answer_type,
                    options=options_list,
                    application_question_field_id=None,
                )
            except Exception as exc:
                self.logger.warning("HITL question not recorded: %s", type(exc).__name__)
                continue
            asked.append(pending_question.question_token)
            if self.send_hitl_notifications:
                _send_telegram_hitl_question(
                    pending_question_id=pending_question.id,
                    application_id=self.application_id,
                )
            else:
                self.logger.info(
                    "[application] dry run: suppressed Telegram HITL notification "
                    "for question_id=%s application_id=%s",
                    pending_question.id, self.application_id,
                )
        if self.intel_context and fields:
            try:
                self.intelligence.on_needs_review(
                    self.intel_context,
                    "Unresolved required fields presented via HITL: "
                    + "; ".join(getattr(f, "question", "") for f in fields)[:500],
                )
            except Exception:
                pass
        return asked

    def _resume_radio_state(self, scope) -> tuple[int, str | None]:
        """(number of resume radios, aria-label of the checked one)."""
        try:
            return tuple(scope.evaluate(
                """(root) => {
                    const radios = [...root.querySelectorAll("input[type='radio']")]
                        .filter(r => /\\.(pdf|docx?)$/i.test(r.getAttribute('aria-label') || ''));
                    const checked = radios.find(r => r.checked);
                    return [radios.length, checked ? checked.getAttribute('aria-label') : null];
                }"""
            ))
        except Exception:
            return 0, None

    def _ensure_resume_uploaded(self) -> str | None:
        """Upload the per-job PDF on the resume step. Returns an error or None.

        Verified live 2026-11-28: the step lists earlier uploads as radios
        labelled with their file names (an old one preselected) and has no
        file input until "Upload resume" is clicked, so without this the
        tailored PDF was never attached.
        """
        if getattr(self, "_resume_uploaded", False):
            return None
        try:
            path = self.form_engine.runner.resolver.resume_override
        except Exception:
            path = None
        if not path:
            try:
                from apps.application_intelligence.resume.latex_tailor import compiled_master

                built, _pages, _msg = compiled_master()
                path = str(built) if built else None
            except Exception:
                path = None
        try:
            dialog = get_open_dialog(self.page)
        except Exception:
            dialog = None
        if dialog is None:
            return None
        try:
            upload = dialog.locator("button:has-text('Upload resume')").first
            if not upload.count() or not upload.is_visible():
                return None  # not the resume step
        except Exception:
            return None
        if not path or not Path(path).is_file():
            return "resume step reached but no compiled resume PDF is available"
        name = Path(path).name
        try:
            handle = dialog.element_handle()
            before_count, before_checked = self._resume_radio_state(handle)
            with self.page.expect_file_chooser(timeout=8_000) as chooser:
                upload.click(timeout=5_000)
            chooser.value.set_files(path)
        except Exception as exc:
            return f"upload control failed ({type(exc).__name__})"
        deadline = time.monotonic() + 15.0
        after_count, after_checked = before_count, before_checked
        while time.monotonic() < deadline:
            try:
                self.page.wait_for_timeout(500)
            except Exception:
                break
            after_count, after_checked = self._resume_radio_state(handle)
            if after_checked == name:
                break
        errors = self._inline_form_errors()
        if after_checked != name:
            return (
                f"uploaded {name} but LinkedIn selected {after_checked!r}"
                + (f"; errors: {'; '.join(errors)}" if errors else "")
            )
        self._resume_uploaded = True
        print(
            f"[resume] uploaded and selected {name} "
            f"(resumes listed {before_count}->{after_count}; previously selected {before_checked!r})"
        )
        return None

    # role=alert also hosts LinkedIn's success toasts ("Resume uploaded
    # successfully"); only error-shaped text there blocks the form.
    _NON_ERROR_ALERT = re.compile(
        r"\b(success(fully)?|uploaded|saved|added|updated|copied)\b", re.I)
    _ERROR_ALERT = re.compile(
        r"\b(required|invalid|enter|please|must|error|select|provide|"
        r"cannot|can't|too (long|short)|exceed|format|failed|whole number|"
        r"larger than|less than|between)\b", re.I)

    @classmethod
    def _looks_like_error(cls, text: str) -> bool:
        if not text:
            return False
        if cls._NON_ERROR_ALERT.search(text) and not re.search(
                r"\b(fail|failed|error|not|couldn't|could not)\b", text, re.I):
            return False
        return bool(cls._ERROR_ALERT.search(text))

    def _inline_form_errors(self) -> list[str]:
        """Visible validation messages inside the application dialog."""
        messages: list[str] = []
        try:
            dialog = get_open_dialog(self.page)
        except Exception:
            dialog = None
        scope = dialog if dialog is not None else self.page
        for selector in self._ERROR_SELECTORS:
            try:
                locator = scope.locator(selector)
                for index in range(min(locator.count(), 8)):
                    item = locator.nth(index)
                    if not item.is_visible():
                        continue
                    text = " ".join((item.inner_text(timeout=500) or "").split())
                    if selector == "[role='alert']" and not self._looks_like_error(text):
                        continue
                    if text and text not in messages and len(text) < 300:
                        messages.append(text)
            except Exception:
                continue
        return messages

    def _validation_stop(self, where: str):
        """Discard and return needs_review when the step shows errors."""
        errors = self._inline_form_errors()
        if not errors:
            return None
        print(f"[form] CODE=FORM_VALIDATION_ERROR {where}: {errors}")
        self._discard_application()
        result = self._result(
            "needs_review",
            "CODE=FORM_VALIDATION_ERROR " + "; ".join(errors)[:400],
        )
        self._record_intelligence_outcome(result)
        return result

    def _discard_application(self) -> None:
        """Close the Easy Apply dialog and discard the draft (best effort)."""
        try:
            if not is_easy_apply_dialog_open(self.page):
                return
        except Exception:
            return
        for selector in ("button[aria-label='Dismiss']", "button[aria-label*='Dismiss']"):
            try:
                button = self.page.locator(selector).first
                if button.count() and button.is_visible():
                    button.click(timeout=3_000)
                    break
            except Exception:
                continue
        for selector in (
            "button[data-control-name='discard_application_confirm_btn']",
            "button[data-test-dialog-secondary-btn]",
            "button:has-text('Discard')",
        ):
            try:
                button = self.page.locator(selector).first
                if button.count() and button.is_visible():
                    button.click(timeout=3_000)
                    print("[form] application draft discarded.")
                    return
            except Exception:
                continue

    _JD_SELECTORS = (
        "#job-details",
        ".jobs-description__content",
        ".jobs-box__html-content",
        "[class*='jobs-description']",
        "[data-testid='job-description']",
        "article",
    )

    def _page_job_header(self) -> tuple[str, str]:
        """(title, company) from the live job page; "" when unknown."""
        title = company = ""
        try:
            raw = (self.page.title() or "").strip()
            # LinkedIn: "<Title> | <Company> | LinkedIn"
            parts = [p.strip() for p in raw.split("|")]
            if len(parts) >= 3 and parts[-1].lower() == "linkedin":
                title, company = parts[0], parts[1]
        except Exception:
            pass
        if not title:
            try:
                heading = self.page.locator("h1").first
                if heading.count():
                    title = " ".join((heading.inner_text(timeout=1_000) or "").split())
            except Exception:
                pass
        return title, company

    def _job_description_text(self, job) -> str:
        text = str(getattr(job, "job_description", "") or "").strip()
        if len(text) >= 200:
            return text
        # Live-verified reader shared with discovery (handles the
        # obfuscated i0l* DOM via data-testid / "About the job").
        try:
            from apps.jobboards.search import extract_job_detail

            detail = extract_job_detail(self.page, job_title_hint=str(getattr(job, "title", "") or ""))
            candidate = str(detail.get("job_description") or "").strip()
            if len(candidate) >= 200:
                return candidate
        except Exception:
            pass
        for selector in self._JD_SELECTORS:
            try:
                locator = self.page.locator(selector).first
                if locator.count():
                    candidate = (locator.inner_text(timeout=1_500) or "").strip()
                    if len(candidate) >= 200:
                        return candidate
            except Exception:
                continue
        return text

    def _selection_decision(self) -> ApplicationResult | None:
        """Skip the job before opening Easy Apply when the fit is too low."""
        try:
            from apps.application_intelligence.resume.latex_tailor import load_settings

            settings = load_settings()
        except Exception:
            return None
        if not settings.get("select_jobs_by_fit", True):
            return None
        choice = getattr(self, "resume_choice", None)
        fit = (getattr(choice, "fit", None) or {}) if choice else {}
        score = fit.get("score")
        if choice is None or score is None:
            return None
        reason = getattr(choice, "reason", "")
        if "job description missing" in reason:
            print("[select] skipped: no job description to judge fit.")
            return self._result("skipped", "CODE=SELECT_NO_JD job description not found; fit unknown.")
        from apps.applications import job_policy

        job = getattr(self, "_current_job", None)
        title = (getattr(self, "_resolved_job_header", None) or ("", ""))[0] or str(getattr(job, "title", "") or "")
        decision = job_policy.evaluate(
            title=title,
            location=str(getattr(job, "location", "") or ""),
            jd_text=getattr(self, "_jd_text", "") or "",
            fit=fit,
        )
        if decision.skip:
            notes = "; ".join(fit.get("reasons", []))
            print(f"[select] skipped: {decision.code} {decision.reason}" + (f" ({notes})" if notes else ""))
            return self._result("skipped", f"CODE={decision.code} {decision.reason}")
        print(f"[select] applying: fit {score:.2f} ({fit.get('band')})")
        return None

    def _prepare_resume(self, job) -> None:
        """Choose the resume PDF for this job and hand it to the form engine."""
        self.resume_choice = None
        self._jd_text = ""
        self._set_job_context(job)
        title = str(getattr(job, "title", "") or "").strip()
        company = str(getattr(job, "company", "") or "").strip()
        if len(title) < 4 or title.lower() in {"more", "see more", "view", "apply"} or not company:
            page_title, page_company = self._page_job_header()
            if page_title and (len(title) < 4 or title.lower() in {"more", "see more", "view", "apply"}):
                print(f"[resume] card title {title!r} replaced from page: {page_title!r}")
                title = page_title
            company = company or page_company
        self._resolved_job_header = (title, company)
        try:
            from apps.application_intelligence.resume.latex_tailor import (
                candidate_years_from_facts,
                tailor_resume_for_job,
            )

            self._jd_text = self._job_description_text(job)
            result = tailor_resume_for_job(
                title=title,
                company=company,
                jd_text=self._jd_text,
                job_id=str(getattr(job, "job_id", "") or getattr(job, "id", "") or ""),
                candidate_years=candidate_years_from_facts(self.profile),
            )
        except Exception as exc:
            print(f"[resume] tailoring skipped ({type(exc).__name__}); using profile resume.")
            return
        self.resume_choice = result
        fit = (result.fit or {}).get("score")
        print(
            "[resume] "
            + ("TAILORED" if result.tailored else "master")
            + (f" fit={fit:.2f}" if isinstance(fit, (int, float)) else "")
            + f" ({result.reason})"
        )
        if result.pdf_path:
            try:
                self.form_engine.runner.resolver.resume_override = result.pdf_path
            except Exception:
                pass

    def _set_job_context(self, job) -> None:
        """Board and country for answers that depend on the job
        ("how did you hear about us", sponsorship, work authorisation)."""
        try:
            from apps.applications.job_policy import job_country

            url = str(getattr(job, "url", "") or getattr(self.page, "url", "") or "")
            board = "LinkedIn" if "linkedin.com" in url else (str(getattr(job, "board", "") or "").title() or None)
            country = job_country(str(getattr(job, "location", "") or ""))
            self.form_engine.runner.job_context = {
                "board": board,
                "country": country if country != "other" else "other",
            }
        except Exception:
            pass

    def _record_intelligence_outcome(
        self,
        result: ApplicationResult,
        snapshot=None,
    ) -> None:
        """Record the application outcome with the intelligence system."""
        if not self.intel_context or not self.intelligence.enabled:
            return

        # Capture final form snapshot if not provided
        if snapshot is None and self.intel_context.current_fingerprint is None:
            try:
                from apps.forms.scanner import snapshot as scan_snapshot
                snapshot = scan_snapshot(self.page)
            except Exception:
                snapshot = None

        self.intelligence.record_outcome(
            ctx=self.intel_context,
            result=result,
            snapshot=snapshot,
            transition_results=[],  # Could be enhanced with actual transition data
        )

    # ========================================================
    # Reset
    # ========================================================

    def _reset(self) -> None:

        self.easy_apply_open = False

        self.state = WorkflowState.JOB_DETAILS
        self.previous_state = None

        self.last_next_signature = ""
        self.repeated_next = 0

        self.intel_context = None
        self.current_hints = None
        self._current_job_id = ""
        self._current_company = ""
        self._current_role_category = None

    # ========================================================
    # State transition with readiness waiting
    # ========================================================

    def _validate_state_preconditions(self, state: WorkflowState) -> bool:
        """Validate preconditions for entering a state.

        Returns True if preconditions are met, False otherwise.
        """
        # Basic validation - can be extended with specific checks
        return True

    def _wait_for_readiness(
        self,
        ready_check: Callable[[], bool],
        timeout_ms: int,
        poll_ms: int = 250,
    ) -> tuple[bool, int]:
        """Poll an observable UI readiness check with a hard bound.

        Returns (ready, waited_ms). Never raises: a failing check
        simply counts as not-ready for that poll.
        """
        deadline = time.monotonic() + max(0, timeout_ms) / 1000
        waited_ms = 0
        while True:
            try:
                if ready_check():
                    return True, waited_ms
            except Exception:
                pass
            if time.monotonic() >= deadline:
                return False, waited_ms
            try:
                self.page.wait_for_timeout(poll_ms)
            except Exception:
                return False, waited_ms
            waited_ms += poll_ms

    def _transition_state(
        self,
        new_state: WorkflowState,
        *,
        ready_wait_ms: int = 0,
        ready_check=None,
    ) -> bool:
        old_state = self.state

        if (
            ready_wait_ms > 0
            and ready_check is not None
        ):
            # Phase 2 item 17: the old code called a non-existent
            # `_wait_until_ready` (only `_wait_for_readiness` exists),
            # so every gated transition raised AttributeError and
            # returned False with a misleading log.
            try:
                ready, _waited = self._wait_for_readiness(
                    ready_check,
                    ready_wait_ms,
                )
                if not ready:
                    self.logger.warning(
                        "CODE=TRANSITION_TIMEOUT State transition "
                        "readiness timeout: %s -> %s "
                        "(waited %sms); NOT transitioning",
                        old_state.value,
                        new_state.value,
                        ready_wait_ms,
                    )
                    return False
            except Exception as exc:
                self.logger.warning(
                    "State transition readiness check failed: "
                    "%s -> %s: %s",
                    old_state.value,
                    new_state.value,
                    exc,
                )
                return False

        self.previous_state = old_state
        self.state = new_state

        self.logger.info(
            "State transition: %s -> %s",
            old_state.value,
            new_state.value,
            extra={
                "from_state": old_state.value,
                "to_state": new_state.value,
                "url": self.page.url,
            },
        )

        return True


    # ========================================================
    # State detection
    # ========================================================

    def _update_state(self) -> None:

        # ----------------------------------------------------
        # High-priority detector
        # ----------------------------------------------------

        try:

            detected = detect_state(
                self.page,
                self.previous_state,
            )

            if (
                detected
                == WorkflowState.SECURITY_CHALLENGE
            ):

                self.state = detected
                self.previous_state = detected

                return

            if (
                detected
                == WorkflowState.SUBMITTED
            ):

                self.state = detected
                self.previous_state = detected

                return

        except Exception:
            pass

        # ----------------------------------------------------
        # Review detection
        # ----------------------------------------------------

        try:

            if is_review_page(
                self.page
            ):

                self.state = WorkflowState.REVIEW
                self.previous_state = (
                    WorkflowState.REVIEW
                )

                return

        except Exception:
            pass

        # ----------------------------------------------------
        # Once Easy Apply is open, stay inside the
        # application state machine.
        # ----------------------------------------------------

        if self.easy_apply_open:

            self.state = (
                WorkflowState.APPLICATION_FORM
            )

            self.previous_state = (
                WorkflowState.APPLICATION_FORM
            )

            return

        # ----------------------------------------------------
        # Detect Easy Apply dialog if state was not latched yet.
        # ----------------------------------------------------

        try:

            if is_easy_apply_dialog_open(
                self.page
            ):

                self.easy_apply_open = True

                self.state = (
                    WorkflowState.APPLICATION_FORM
                )

                self.previous_state = (
                    WorkflowState.APPLICATION_FORM
                )

                return

        except Exception:
            pass

        # ----------------------------------------------------
        # Default
        # ----------------------------------------------------

        self.state = WorkflowState.JOB_DETAILS

        self.previous_state = (
            WorkflowState.JOB_DETAILS
        )

    # ========================================================
    # Job details
    # ========================================================

    def _handle_job_details(
        self,
    ) -> ApplicationResult | None:

        # ========================================================
        # Already opened Easy Apply
        # ========================================================
        if self.easy_apply_open:
            self.state = WorkflowState.APPLICATION_FORM
            return None


        # ========================================================
        # Initialize application intelligence
        # ========================================================
        if self.intel_context is None:
            job_id = (
                getattr(self, "_current_job_id", "")
                or str(uuid.uuid4())
            )

            company = (
                getattr(self, "_current_company", "")
                or ""
            )

            role_category = getattr(
                self,
                "_current_role_category",
                None,
            )

            self.intel_context = (
                self.intelligence.start_application(
                    job_id=job_id,
                    company=company,
                    role_category=role_category,
                )
            )
            # CRITICAL: Set page reference for JD extraction
            self.intel_context.page = self.page

            self.intelligence.on_job_opened(
                self.intel_context
            )

        # ========================================================
        # Detect application method
        # ========================================================
        try:
            from apps.applications.application_method import (
                AUTH_REQUIRED,
                CHECKPOINT,
                EASY_APPLY,
                EXTERNAL_APPLY,
                JOB_UNAVAILABLE,
                NO_APPLY_BUTTON,
                detect_application_method,
            )

            verdict = detect_application_method(
                self.page
            )

        except Exception as exc:
            self.logger.warning(
                "Application-method detection failed: "
                f"{type(exc).__name__}: {exc}"
            )

            result = self._result(
                "failed",
                (
                    "Application-method detection failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        self.logger.info(
            f"Application method: {verdict.method} "
            f"({verdict.evidence})"
        )

        # ========================================================
        # Security challenge
        # ========================================================
        if verdict.method == CHECKPOINT:

            if self.intel_context:
                self.intelligence.on_blocked(
                    self.intel_context,
                    "Security challenge on job page",
                )

            result = self._result(
                "security_challenge",
                (
                    "Security challenge on job page: "
                    f"{verdict.evidence}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # Authentication required
        # ========================================================
        if verdict.method == AUTH_REQUIRED:

            if self.intel_context:
                self.intelligence.on_blocked(
                    self.intel_context,
                    "Authentication required on job page",
                )

            result = self._result(
                "auth_required",
                (
                    "Authentication required on job page: "
                    f"{verdict.evidence}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # Job unavailable
        # ========================================================
        if verdict.method == JOB_UNAVAILABLE:

            if self.intel_context:
                self.intelligence.on_blocked(
                    self.intel_context,
                    "Job unavailable",
                )

            result = self._result(
                "unavailable",
                (
                    "Job unavailable: "
                    f"{verdict.evidence}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # Selection: build the per-job resume, then skip the job
        # here (job details visible, before Easy Apply) when the fit
        # is too low. Runs after the auth / security / unavailable checks so those
        # keep their own outcomes.
        # ========================================================
        if getattr(self, "resume_choice", None) is None and getattr(self, "_current_job", None) is not None:
            self._prepare_resume(self._current_job)
            skip = self._selection_decision()
            if skip is not None:
                return skip

        # ========================================================
        # External application
        # ========================================================
        if verdict.method == EXTERNAL_APPLY:

            try:
                self.logger.info(
                    "External Apply detected; performing final "
                    "Easy Apply safety check before skipping."
                )

                clicked_easy_apply = click_easy_apply(
                    self.page
                )

            except Exception as exc:
                self.logger.warning(
                    "Easy Apply safety check failed: "
                    f"{type(exc).__name__}: {exc}"
                )

                clicked_easy_apply = False

            if clicked_easy_apply:

                self.easy_apply_open = True

                if self.intel_context:
                    self.intelligence.on_easy_apply_detected(
                        self.intel_context
                    )

                self.logger.info(
                    "Easy Apply found and clicked during "
                    "external-apply fallback."
                )

                # click_easy_apply() has already confirmed that
                # the application dialog opened.
                #
                # Do NOT wait another 8 seconds here.
                self.state = WorkflowState.APPLICATION_FORM

                return None

            if self.external_applications:
                self.logger.info(
                    "External application path selected; "
                    "external applications enabled."
                )

                result = self._result(
                    "external_application",
                    (
                        "External application path: "
                        f"{verdict.evidence}"
                    ),
                )
                result.external_url = verdict.control_href or ""

                self._record_intelligence_outcome(result)
                return result

            self.logger.info(
                "External application path; Easy Apply-only mode."
            )

            result = self._result(
                "skipped_external",
                (
                    "External application (Easy Apply-only mode): "
                    f"{verdict.evidence}"
                ),
            )
            result.external_url = verdict.control_href or ""

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # No apply button
        # ========================================================
        if verdict.method == NO_APPLY_BUTTON:

            self.logger.info(
                "No apply path available."
            )

            result = self._result(
                "skipped",
                (
                    "No apply control available: "
                    f"{verdict.evidence}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # Unknown method
        # ========================================================
        if verdict.method != EASY_APPLY:

            self.logger.warning(
                f"Unclassified application method: "
                f"{verdict.method}"
            )

            result = self._result(
                "needs_review",
                (
                    "Unclassified application method "
                    f"({verdict.method}): "
                    f"{verdict.evidence}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # EASY APPLY
        # ========================================================
        try:
            clicked = click_easy_apply(
                self.page
            )

        except Exception as exc:
            self.logger.warning(
                "Easy Apply click failed: "
                f"{type(exc).__name__}: {exc}"
            )

            result = self._result(
                "failed",
                (
                    "Easy Apply click failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        if not clicked:

            result = self._result(
                "failed",
                (
                    "Easy Apply was detected but the dialog "
                    "did not open; selector or page-state failure, "
                    "not proof of absence."
                ),
            )

            self._record_intelligence_outcome(result)
            return result

        # ========================================================
        # Easy Apply dialog is already confirmed open
        # ========================================================
        self.easy_apply_open = True

        if self.intel_context:
            self.intelligence.on_easy_apply_detected(
                self.intel_context
            )

        self.logger.info(
            "Easy Apply clicked and dialog confirmed open."
        )

        # Wait for the modal's form controls to actually render.
        # A fixed 8-second sleep was removed for speed, but the dialog
        # shell appears ~35ms after the Apply click while its fields
        # arrive later, so the scanner ran against an empty modal and
        # gave up with "no fields detected". This polls instead of
        # sleeping: it returns as soon as fields exist (no added cost in
        # the common case) and is hard-bounded when they never appear.
        try:
            def _easy_apply_fields_ready() -> bool:
                return has_application_fields(self.page)

            _ready, _waited = self._wait_for_readiness(
                _easy_apply_fields_ready,
                timeout_ms=8000,
                poll_ms=200,
            )
            print(
                "[easy_apply] Field readiness wait: "
                f"ready={_ready} waited={_waited}ms"
            )
        except Exception as exc:
            print(
                "[easy_apply] Field readiness wait failed: "
                f"{type(exc).__name__}: {exc}"
            )

        self.state = WorkflowState.APPLICATION_FORM

        return None


    # ========================================================
    # Form readiness verification
    # ========================================================

    def _verify_application_form_loaded(self) -> bool:
        """Verify the Easy Apply application form has loaded properly.

        Returns True if the form dialog is visible and has input fields,
        False otherwise. Used as a bounded readiness check after clicking
        Easy Apply to ensure the form is actually ready for interaction.
        """
        try:
            # Check if the Easy Apply dialog is open
            if not is_easy_apply_dialog_open(self.page):
                return False

            # Check if there are form fields visible (indicates form is loaded)
            return has_application_fields(self.page)
        except Exception:
            return False

    # ========================================================
    # Form
    # ========================================================

    def _daily_limit_text(self) -> str | None:
        """LinkedIn's "daily Easy Apply limit reached" message, if shown."""
        try:
            from apps.pacing.linkedin import LinkedInEvent, classify_linkedin_text

            dialog = get_open_dialog(self.page)
            text = dialog.inner_text(timeout=1_500) if dialog is not None else ""
            signal = classify_linkedin_text(text[:4000])
        except Exception:
            return None
        if signal.event is LinkedInEvent.EASY_APPLY_PAUSE:
            return signal.matched_text
        return None

    def _handle_form(
        self,
    ) -> ApplicationResult | None:
        print("[form] Starting intelligence-driven form pipeline...")

        limit = self._daily_limit_text()
        if limit:
            print(f"[form] CODE=EASY_APPLY_DAILY_LIMIT LinkedIn says: {limit!r}; stopping for today.")
            self._discard_application()
            result = self._result("rate_limited", f"CODE=EASY_APPLY_DAILY_LIMIT {limit}")
            self._record_intelligence_outcome(result)
            return result

        # ====================================================
        # Phase 1: SCAN the form (no filling yet)
        # ====================================================
        if self.intel_context:
            self.intelligence.on_form_processing(self.intel_context)

        print(
            "[form][debug] profile type="
            f"{type(self.form_engine.profile).__name__}"
        )
        print(
            "[form][debug] profile keys="
            f"{list(self.form_engine.profile.keys())}"
        )

        # Scan the form to get fields without filling
        try:
            # Use the scanner directly for initial scan
            snapshot = self.form_engine.runner.scanner.scan(self.page)
            print(f"[form] Initial scan: {len(snapshot.fields)} fields detected")
        except Exception as e:
            self.logger.warning(f"Initial scan failed: {e}")
            result = self._result(
                "needs_review",
                f"Form scan failed: {e}",
            )
            self._record_intelligence_outcome(result)
            return result

        if not snapshot.fields:
            result = self._result(
                "needs_review",
                "Application dialog is open but no form fields were detected.",
            )
            self._record_intelligence_outcome(result, snapshot)
            return result

        # ====================================================
        # Phase 1.2: RESUME — on LinkedIn's resume step, upload this
        # job's compiled/tailored PDF and verify it is the selected one.
        # ====================================================
        resume_error = self._ensure_resume_uploaded()
        if resume_error:
            print(f"[resume] CODE=RESUME_UPLOAD_FAILED {resume_error}")
            self._discard_application()
            result = self._result("needs_review", f"CODE=RESUME_UPLOAD_FAILED {resume_error}")
            self._record_intelligence_outcome(result, snapshot)
            return result

        # ====================================================
        # Phase 1.5: PLAN — resolve every required empty field
        # offline BEFORE typing anything. If any cannot be answered
        # from facts, nothing is filled: the questions go to the
        # human in one batch and the dialog is discarded. The job is
        # retried later, when the learned answers make it complete.
        # ====================================================
        blocked = self._plan_unanswerable(snapshot)
        if blocked:
            print(
                f"[plan] {len(blocked)} required question(s) cannot be answered "
                "from facts; not filling this application:"
            )
            for field in blocked:
                print(f"[plan]   - {field.question[:100]!r}")
            asked = self._ask_human(blocked)
            self._discard_application()
            result = self._result(
                "needs_review",
                (
                    f"CODE=PLAN_BLOCKED {len(blocked)} required question(s) need answers "
                    f"before this application can be completed ({len(asked)} recorded"
                    + (" and sent to Telegram" if self.send_hitl_notifications else "; Telegram suppressed in dry run")
                    + "); nothing typed on this step; draft discarded."
                ),
            )
            self._record_intelligence_outcome(result, snapshot)
            return result

        # ====================================================
        # Phase 2: INTELLIGENCE PROCESSING
        # - Extract & classify questions
        # - Generate candidate answers
        # - Validate answers
        # - Map to DOM controls
        # ====================================================
        if self.intel_context:
            # Detect if we're in a frame (for Greenhouse, etc.)
            frame = None
            try:
                # An open dialog in the main document is the form; only
                # look for an application iframe when there is none
                # (LinkedIn pages carry unrelated iframes).
                if get_open_dialog(self.page) is None:
                    from apps.forms.scanner import find_application_frame
                    frame = find_application_frame(self.page)
            except Exception:
                pass

            detection_output = self.intelligence.on_form_detected(
                self.intel_context,
                snapshot,
                step_count=1,
                has_review=False,
                has_submit=False,
                frame=frame,
            )

            # Get the classified question set
            if detection_output.question_set:
                self.intel_context.question_set = detection_output.question_set

            # Generate candidate answers for all classified questions
            generated_answers = self.intelligence.generate_candidate_answers(
                self.intel_context
            )
            print(f"[form] Generated {len(generated_answers)} candidate answers")

            # Map answers to form controls
            resolver_hints, mapping_warnings = self.intelligence.map_answers_to_form_controls(
                self.intel_context,
                snapshot,
            )
            for w in mapping_warnings:
                self.logger.warning("Answer mapping: %s", w)

            # Convert resolver hints to format expected by form engine
            if resolver_hints:
                from apps.applications.intelligence.adaptive_hints import ResolverHints
                adaptive_resolver_hints = ResolverHints(
                    field_hints=resolver_hints,
                    confidence=0.85,
                )
            else:
                adaptive_resolver_hints = None

            # Also get scanner hints
            scanner_hints = detection_output.scanner_hints
        else:
            adaptive_resolver_hints = None
            scanner_hints = None

        # ====================================================
        # Phase 3: FILL the form with validated answers
        # ====================================================
        try:
            engine_result = self.form_engine.process(
                self.page,
                scanner_hints=scanner_hints,
                resolver_hints=adaptive_resolver_hints,
            )

        except RemoteOnlyRejection as rejection:
            print(f"[form] REJECTED: {rejection}")

            result = self._result(
                "rejected_non_remote",
                str(rejection),
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot if hasattr(result, "snapshot") else None,
            )

            return result

        result = engine_result.result

        print(
            f"[form] passes={result.passes} "
            f"fields={len(result.snapshot.fields)} "
            f"filled={result.filled} "
            f"remaining={len(result.unresolved)} "
            f"reason={result.stopped_reason}"
        )

        # ====================================================
        # Phase 4: Handle unresolved fields
        # ====================================================
        if self.intel_context and result.snapshot.fields:
            # Check for high-risk unresolved questions
            high_risk_unresolved = []
            for field in result.unresolved:
                if getattr(field, "required", False):
                    # Check if this is a high-risk category
                    qid = None
                    for q in self.intel_context.question_set.questions:
                        if self.intelligence._questions_match(q.question_text, field.question):
                            qid = q.question_id
                            break

                    if qid and qid in self.intel_context.generated_answers:
                        ans = self.intel_context.generated_answers[qid]
                        if ans.requires_human_review or ans.validation_status in ("BLOCKED", "NEEDS_HUMAN_REVIEW", "INSUFFICIENT_EVIDENCE"):
                            high_risk_unresolved.append((field, ans))

            if high_risk_unresolved:
                self.logger.warning(
                    "High-risk unresolved fields: %s", len(high_risk_unresolved)
                )
                for field, ans in high_risk_unresolved:
                    self.logger.warning(
                        "  - %s: %s", field.question[:80], ans.review_reason
                    )

        # No form fields (should have been caught earlier)
        if not result.snapshot.fields:
            result = self._result(
                "needs_review",
                "Application dialog is open but no form fields were detected.",
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot if hasattr(result, "snapshot") else None,
            )

            return result

        # ====================================================
        # Unresolved required fields
        # ====================================================
        required_unresolved = [
            field
            for field in result.unresolved
            if getattr(field, "required", False)
        ]

        if required_unresolved:
            asked = self._ask_human(required_unresolved)
            self._discard_application()
            return self._result(
                "needs_review",
                (
                    f"{len(asked)} required form field(s) awaiting human input. "
                    "Please check Telegram for the questions and reply "
                    "with the Question ID token "
                    "(e.g. Q-8F32A1 Yes)."
                ),
            )

        # ====================================================
        # All detectable required fields are complete
        # ====================================================
        print("[form] All detectable required fields are complete.")

        # ====================================================
        # Review page already visible
        # ====================================================
        try:
            if is_review_page(self.page):
                print("[form] Review page already detected.")

                self.state = WorkflowState.REVIEW

                if self.intel_context:
                    self.intelligence.on_review(self.intel_context)

                return self._handle_review()

        except Exception:
            pass

        # ====================================================
        # IMPORTANT:
        # Detect a REAL final submit button.
        #
        # find_submit_button() is broad and can return things like:
        #   "Next"
        #   "Review job post"
        #
        # Therefore do NOT treat any non-None result as final submit.
        # ====================================================
        final_submit_button = None

        try:
            candidate = find_submit_button(self.page)

            if candidate is not None:
                try:
                    button_text = (
                        candidate.inner_text(timeout=1000)
                        or ""
                    ).strip().lower()
                except Exception:
                    button_text = ""

                try:
                    aria_label = (
                        candidate.get_attribute("aria-label")
                        or ""
                    ).strip().lower()
                except Exception:
                    aria_label = ""

                combined_text = f"{button_text} {aria_label}".strip()

                is_final_submit = (
                    button_text == "submit application"
                    or "submit application" in button_text
                    or "submit application" in aria_label
                    or combined_text == "submit application"
                )

                if is_final_submit:
                    final_submit_button = candidate

                    print(
                        "[form] REAL final Submit Application "
                        f"detected: text='{button_text}', "
                        f"aria='{aria_label}'"
                    )

        except Exception as exc:
            print(
                "[form] Final submit detection failed: "
                f"{type(exc).__name__}: {exc}"
            )

        # ====================================================
        # Final submit already visible
        # ====================================================
        if final_submit_button is not None:

            self.state = WorkflowState.REVIEW

            if self.intel_context:
                self.intelligence.on_review(self.intel_context)

            print(
                "[form] Final Submit Application is already visible. "
                "Passing control to review handler."
            )

            return self._handle_review()

        # ====================================================
        # Explicit Review button
        # ====================================================
        review_button = self._safe_review()

        if review_button is not None:

            print("[form] Review control detected.")

            stop = self._validation_stop("before Review")
            if stop is not None:
                return stop

            try:
                review_button.scroll_into_view_if_needed(
                    timeout=3000
                )

                review_button.click(
                    timeout=8000
                )

            except Exception as exc:

                result = self._result(
                    "failed",
                    (
                        "Review click failed: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

                self._record_intelligence_outcome(
                    result,
                    result.snapshot if hasattr(result, "snapshot") else None,
                )

                return result

            print(
                "[form] Review clicked. "
                "Waiting for final review state..."
            )

            # ------------------------------------------------
            # Wait for Review -> final submission state
            # ------------------------------------------------
            deadline = time.monotonic() + 8.0

            while time.monotonic() < deadline:

                self.page.wait_for_timeout(300)

                # --------------------------------------------
                # Already submitted
                # --------------------------------------------
                try:
                    if is_submitted(self.page):

                        self.state = WorkflowState.SUBMITTED

                        result = self._result(
                            "applied",
                            "Application submission confirmed.",
                        )

                        self._record_intelligence_outcome(
                            result,
                            result.snapshot
                            if hasattr(result, "snapshot")
                            else None,
                        )

                        return result

                except Exception:
                    pass

                # --------------------------------------------
                # Check for REAL final submit control
                # --------------------------------------------
                try:
                    candidate = find_submit_button(self.page)

                    if candidate is not None:

                        try:
                            button_text = (
                                candidate.inner_text(timeout=1000)
                                or ""
                            ).strip().lower()
                        except Exception:
                            button_text = ""

                        try:
                            aria_label = (
                                candidate.get_attribute("aria-label")
                                or ""
                            ).strip().lower()
                        except Exception:
                            aria_label = ""

                        if (
                            button_text == "submit application"
                            or "submit application" in button_text
                            or "submit application" in aria_label
                        ):
                            print(
                                "[form] Final Submit Application "
                                "control detected after Review."
                            )

                            self.state = WorkflowState.REVIEW

                            return self._handle_review()

                except Exception:
                    pass

                # --------------------------------------------
                # Review page detected normally
                # --------------------------------------------
                try:
                    if is_review_page(self.page):

                        print("[form] Review state confirmed.")

                        self.state = WorkflowState.REVIEW

                        if self.intel_context:
                            self.intelligence.on_review(self.intel_context)

                        return self._handle_review()

                except Exception:
                    pass

            # Capture only visible control labels when final-review detection
            # fails. This makes selector misses diagnosable without logging
            # page text or applicant-entered values.
            try:
                dialog = get_open_dialog(self.page)
                button_labels: list[tuple[str, str]] = []
                if dialog is not None:
                    buttons = dialog.locator("button, [role='button']")
                    for index in range(min(buttons.count(), 40)):
                        button = buttons.nth(index)
                        if not button.is_visible():
                            continue
                        text = (button.inner_text(timeout=300) or "").strip()[:80]
                        aria = (button.get_attribute("aria-label") or "").strip()[:80]
                        button_labels.append((text, aria))
                self.logger.warning(
                    "CODE=REVIEW_SUBMIT_NOT_FOUND dialog=%s visible_buttons=%r",
                    dialog is not None,
                    button_labels,
                )
            except Exception:
                self.logger.exception(
                    "Failed to collect safe review control diagnostics"
                )

            stop = self._validation_stop("after Review")
            if stop is not None:
                return stop
            self._discard_application()
            result = self._result(
                "needs_review",
                (
                    "Review was clicked, but the final "
                    "submission state could not be verified; "
                    "draft discarded."
                ),
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot
                if hasattr(result, "snapshot")
                else None,
            )

            return result

        # ====================================================
        # Next
        # ====================================================
        next_button = self._safe_next()

        if next_button is None:

            result = self._result(
                "needs_review",
                (
                    "Form is complete, but "
                    "Next, Review, or Submit Application "
                    "could not be detected."
                ),
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot
                if hasattr(result, "snapshot")
                else None,
            )

            return result

        # ====================================================
        # Loop protection
        # ====================================================
        action_key = self._next_key(
            next_button,
            result.snapshot.signature,
        )

        if action_key == self.last_next_signature:

            self.repeated_next += 1

        else:

            self.last_next_signature = action_key
            self.repeated_next = 1

        if self.repeated_next > 2:

            result = self._result(
                "skipped",
                "Repeated Next action blocked.",
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot
                if hasattr(result, "snapshot")
                else None,
            )

            return result

        # ====================================================
        # No inline validation errors may remain before Next.
        # ====================================================
        errors = self._inline_form_errors()
        if errors:
            print(f"[form] CODE=FORM_VALIDATION_ERROR before Next: {errors}")
            self._discard_application()
            result = self._result(
                "needs_review",
                "CODE=FORM_VALIDATION_ERROR " + "; ".join(errors)[:400],
            )
            self._record_intelligence_outcome(result)
            return result

        # ====================================================
        # Click Next
        # ====================================================
        try:

            next_button.scroll_into_view_if_needed(
                timeout=3000
            )

            next_button.click(
                timeout=8000
            )

        except Exception as exc:

            result = self._result(
                "failed",
                (
                    "Next click failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot
                if hasattr(result, "snapshot")
                else None,
            )

            return result

        print(
            "[form] Next clicked. "
            "Waiting for transition..."
        )

        if self.intel_context:
            self.intelligence.on_next_transition(
                self.intel_context,
                success=True,
            )

        # ====================================================
        # Verify transition
        # ====================================================
        transition = self._wait_transition(
            result.snapshot.signature
        )

        # ----------------------------------------------------
        # Another form page
        # ----------------------------------------------------
        if transition == "form":

            self.previous_state = (
                WorkflowState.APPLICATION_FORM
            )

            return None

        # ----------------------------------------------------
        # Review
        # ----------------------------------------------------
        if transition == "review":

            self.state = WorkflowState.REVIEW

            if self.intel_context:
                self.intelligence.on_review(
                    self.intel_context
                )

            return self._handle_review()

        # ----------------------------------------------------
        # Submitted
        # ----------------------------------------------------
        if transition == "submitted":

            self.state = WorkflowState.SUBMITTED

            result = self._result(
                "applied",
                "Application submission confirmed.",
            )

            self._record_intelligence_outcome(
                result,
                result.snapshot
                if hasattr(result, "snapshot")
                else None,
            )

            return result

        # ====================================================
        # Transition could not be verified
        # ====================================================
        errors = self._inline_form_errors()
        self._discard_application()
        result = self._result(
            "needs_review",
            (
                "CODE=FORM_VALIDATION_ERROR " + "; ".join(errors)[:400]
                if errors
                else "Next was clicked but the form transition could not be verified."
            ),
        )

        self._record_intelligence_outcome(
            result,
            result.snapshot
            if hasattr(result, "snapshot")
            else None,
        )

        return result


    # ========================================================
    # Safe UI controls
    # ========================================================

    def _safe_next(
        self,
    ):

        try:

            return find_next_button(
                self.page
            )

        except Exception:
            return None

    def _safe_review(self):
        try:
            return find_review_button(self.page)
        except Exception as exc:
            self.logger.warning(
                "Review button detection failed: %s",
                exc,
            )
            return None


    def _safe_submit(self):
        try:
            return find_submit_button(self.page)
        except Exception as exc:
            self.logger.warning(
                "Final submit detection failed: %s",
                exc,
            )
            return None

    # ========================================================
    # Next action key
    # ========================================================

    def _next_key(
        self,
        button,
        signature: str,
    ) -> str:

        try:

            text = (
                button.inner_text()
                .strip()
                .lower()
            )

        except Exception:

            text = "next"

        return (
            f"next:{text}:"
            f"{signature}"
        )

    # ========================================================
    # Wait for transition
    # ========================================================

    def _wait_transition(
        self,
        old_signature: str,
        timeout_ms: int = 8_000,
    ) -> str:
        """
        Wait for LinkedIn to transition after clicking Next.

        A transition can be detected through several independent signals:

        1. Application was submitted.
        2. Review page became visible.
        3. LinkedIn's application progress indicator changed.
        Example: 1/4 pages -> 2/4 pages.
        4. The scanned form signature changed.

        We deliberately do not depend only on the scanner signature because
        LinkedIn may re-render the application dialog while keeping enough
        DOM structure identical for the scanner to produce the same signature.
        """

        deadline = (
            time.monotonic()
            + (
                timeout_ms
                / 1000
            )
        )

        # ------------------------------------------------------------
        # Capture the current LinkedIn application progress.
        #
        # Typical LinkedIn text:
        #
        #     1/4 pages
        #     2/4 pages
        #
        # We use this as a strong transition signal.
        # ------------------------------------------------------------

        def _progress_text() -> str | None:

            selectors = (
                'dialog[open]',
                '[role="dialog"]',
                '[aria-modal="true"]',
                '.jobs-easy-apply-modal',
            )

            for selector in selectors:

                try:

                    locator = self.page.locator(
                        selector
                    )

                    count = locator.count()

                    for index in range(count):

                        element = locator.nth(
                            index
                        )

                        if not element.is_visible():
                            continue

                        text = (
                            element.inner_text()
                            .strip()
                        )

                        if not text:
                            continue

                        match = re.search(
                            r"\b(\d+)\s*/\s*(\d+)\s*pages?\b",
                            text,
                            flags=re.IGNORECASE,
                        )

                        if match:

                            return (
                                f"{match.group(1)}/"
                                f"{match.group(2)}"
                            )

                except Exception:
                    continue

            # --------------------------------------------------------
            # Fallback: search the visible page text.
            # --------------------------------------------------------

            try:

                text = (
                    self.page.locator(
                        "body"
                    )
                    .inner_text()
                    .strip()
                )

                match = re.search(
                    r"\b(\d+)\s*/\s*(\d+)\s*pages?\b",
                    text,
                    flags=re.IGNORECASE,
                )

                if match:

                    return (
                        f"{match.group(1)}/"
                        f"{match.group(2)}"
                    )

            except Exception:
                pass

            return None

        # ------------------------------------------------------------
        # Capture progress before waiting.
        #
        # NOTE:
        # The caller invokes this immediately after clicking Next, so
        # LinkedIn may already have updated the progress indicator.
        # If it has changed from what the scanner previously represented,
        # this gives us another useful signal.
        # ------------------------------------------------------------

        initial_progress = _progress_text()

        print(
            "[transition] "
            f"waiting up to {timeout_ms}ms "
            f"old_signature={old_signature!r} "
            f"initial_progress={initial_progress!r}"
        )

        # ------------------------------------------------------------
        # Track the first observed progress value.
        #
        # If we initially observe "2/4" after clicking Next, we cannot
        # know from this function alone whether "1/4" was the previous
        # state. Therefore we continue checking the scanner as well.
        # ------------------------------------------------------------

        observed_progress = initial_progress

        # ------------------------------------------------------------
        # Poll until one of the transition signals succeeds.
        # ------------------------------------------------------------

        while (
            time.monotonic()
            < deadline
        ):

            # Small polling interval.
            self.page.wait_for_timeout(
                250
            )

            # ========================================================
            # 1. SUBMITTED
            # ========================================================

            try:

                if is_submitted(
                    self.page
                ):

                    print(
                        "[transition] "
                        "submitted detected."
                    )

                    return "submitted"

            except Exception as exc:

                print(
                    "[transition] "
                    f"submitted check error: "
                    f"{type(exc).__name__}: {exc}"
                )

            # ========================================================
            # 2. REVIEW
            # ========================================================

            try:

                if is_review_page(
                    self.page
                ):

                    print(
                        "[transition] "
                        "review page detected."
                    )

                    return "review"

            except Exception as exc:

                print(
                    "[transition] "
                    f"review check error: "
                    f"{type(exc).__name__}: {exc}"
                )

            # ========================================================
            # 3. PROGRESS INDICATOR
            # ========================================================

            try:

                current_progress = _progress_text()

                if current_progress:

                    if (
                        observed_progress is None
                    ):

                        observed_progress = (
                            current_progress
                        )

                    elif (
                        current_progress
                        != observed_progress
                    ):

                        print(
                            "[transition] "
                            "progress changed: "
                            f"{observed_progress} "
                            "-> "
                            f"{current_progress}"
                        )

                        return "form"

            except Exception as exc:

                print(
                    "[transition] "
                    f"progress check error: "
                    f"{type(exc).__name__}: {exc}"
                )

            # ========================================================
            # 4. FORM SIGNATURE
            # ========================================================

            try:

                from apps.forms.scanner import (
                    snapshot,
                )

                current = snapshot(
                    self.page
                )

                current_signature = (
                    current.signature
                )

                print(
                    "[transition] "
                    f"signature={current_signature!r} "
                    f"old={old_signature!r}"
                )

                if (
                    current_signature
                    and current_signature
                    != old_signature
                ):

                    print(
                        "[transition] "
                        "form signature changed."
                    )

                    return "form"

            except Exception as exc:

                print(
                    "[transition] "
                    f"scanner check error: "
                    f"{type(exc).__name__}: {exc}"
                )

        # ------------------------------------------------------------
        # Nothing conclusively changed. Phase 2 item 16: NEVER proceed
        # as if a transition happened. Return "same" so the caller
        # routes to needs_review with CODE=TRANSITION_TIMEOUT.
        # ------------------------------------------------------------

        print(
            "[transition] CODE=TRANSITION_TIMEOUT "
            "timeout: no transition signal detected."
        )
        try:
            from apps.observability.code_stats import record as _record

            _record("TRANSITION_TIMEOUT")
        except Exception:
            pass

        return "same"
    # ========================================================
    # Review
    # ========================================================

    def _handle_review(
        self,
    ) -> ApplicationResult:

        print(
            "[agent] Application reached review."
        )

        # ----------------------------------------------------
        # Final submit control
        # ----------------------------------------------------

        submit = (
            self._safe_submit()
        )

        if submit is None:

            result = self._result(
                "needs_review",
                (
                    "Review page detected "
                    "but final submit control "
                    "was not found."
                ),
            )
            self._record_intelligence_outcome(result)
            return result

        # ----------------------------------------------------
        # Manual mode
        # ----------------------------------------------------

        if not self.auto_submit:

            result = self._result(
                "ready_to_submit",
                (
                    "Application reached review; "
                    "auto_submit is disabled."
                ),
            )
            self._record_intelligence_outcome(result)
            return result

        # ----------------------------------------------------
        # Submit
        # ----------------------------------------------------

        if self.intel_context:
            self.intelligence.on_submit_ready(self.intel_context)
            self.intelligence.on_submission_attempted(self.intel_context)

        try:

            submit.scroll_into_view_if_needed(
                timeout=3000
            )

            submit.click(
                timeout=10_000
            )

        except Exception as exc:

            result = self._result(
                "failed",
                (
                    "Submit failed: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                ),
            )
            self._record_intelligence_outcome(result)
            return result

        # ----------------------------------------------------
        # Verify submission — Phase 2 item 18.
        # A click alone is NEVER success. Poll the broad
        # confirmation signals (detector + dialog text) for the
        # full confirmation timeout, log evidence on both paths.
        # ----------------------------------------------------

        try:
            from apps.applications.easy_apply import _collect_confirmation_evidence
        except Exception:
            _collect_confirmation_evidence = None  # type: ignore[assignment]

        try:
            from apps.configs.models import get_confirmation_timeout_ms
        except Exception:
            get_confirmation_timeout_ms = None  # type: ignore[assignment]

        if callable(get_confirmation_timeout_ms):
            try:
                _timeout_ms = int(get_confirmation_timeout_ms())
            except Exception:
                _timeout_ms = 15_000
        else:
            _timeout_ms = 15_000

        deadline = (
            time.monotonic()
            + _timeout_ms / 1000
        )

        while (
            time.monotonic()
            < deadline
        ):

            self.page.wait_for_timeout(
                400
            )

            try:

                if is_submitted(
                    self.page
                ) or (
                    _collect_confirmation_evidence is not None
                    and _collect_confirmation_evidence(self.page)
                ):

                    self.state = (
                        WorkflowState.SUBMITTED
                    )

                    if self.intel_context:
                        self.intelligence.on_confirmed(self.intel_context)

                    try:
                        ev = (
                            _collect_confirmation_evidence(self.page)
                            if _collect_confirmation_evidence is not None
                            else []
                        )
                    except Exception:
                        ev = []
                    self.logger.info(
                        "CODE=SUBMISSION_CONFIRMED Application "
                        "submitted successfully. evidence=%s",
                        ev,
                    )
                    result = self._result(
                        "applied",
                        (
                            "Application "
                            "submitted successfully."
                        ),
                    )
                    self._record_intelligence_outcome(result)
                    return result

            except Exception:
                pass

        self.logger.error(
            "CODE=SUBMISSION_UNCONFIRMED Submit was clicked "
            "but confirmation was not verified within %sms.",
            _timeout_ms,
        )
        # Submit was clicked but no confirmation signal appeared. This
        # is deliberately NOT "applied" (a click is not proof) and NOT
        # "needs_review" (the application is not waiting on a human
        # answer) — it is its own terminal state so a high-volume run
        # can tell unverified submissions apart from genuine blockers.
        result = self._result(
            "confirmation_wait",
            (
                "Submit was clicked "
                "but confirmation "
                "was not verified "
                f"within {_timeout_ms}ms "
                "(SUBMISSION_UNVERIFIED)."
            ),
        )
        self._record_intelligence_outcome(result)
        return result
    def _validated_application_id(self) -> int:
        value = self.application_id

        if value is None:
            raise RuntimeError(
                "HITL requires a Django Application.id, but application_id is None."
            )

        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                "Invalid HITL application_id. "
                f"Expected Django Application.id, got {value!r}."
            ) from exc

        if value <= 0:
            raise RuntimeError(
                f"Invalid HITL application_id: {value}"
            )

        return value

def _new_question_token() -> str:
    import random
    import string

    return f"Q-{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}"


_HITL_ANSWER_TYPES = {
    "text", "integer", "number", "boolean", "single_choice", "multi_choice", "date", "duration",
}


def _hitl_answer_shape(field) -> tuple[str, list[str] | None]:
    """Map a form control to the HITL answer type and option labels.

    Choice controls now carry their options, so the human sees the real
    choices and the answer can be replayed into the same control.
    """
    kind = getattr(getattr(field, "kind", None), "value", "") or "text"
    options = [
        str(getattr(opt, "label", "") or getattr(opt, "value", "")).strip()
        for opt in (getattr(field, "options", None) or [])
    ]
    options = [
        o for o in options
        if o and not o.lower().startswith(("select", "choose", "--", "please select"))
    ] or None
    if kind in {"select", "radio", "combobox"}:
        answer_type = "single_choice" if options else "text"
    elif kind == "checkbox":
        answer_type = "multi_choice" if options and len(options) > 1 else "boolean"
    elif kind == "number":
        answer_type = "number"
    elif kind == "date":
        answer_type = "date"
    else:
        answer_type = kind if kind in _HITL_ANSWER_TYPES else "text"
    return answer_type, options


def _send_telegram_hitl_question(
    pending_question_id: int,
    application_id: int,
) -> None:
    """Send a HITL question to the authorized Telegram user.

    This function is normally called after the pending question has been
    persisted, often through ``transaction.on_commit``.

    Args:
        pending_question_id: ID of the PendingUserQuestion to send.
        application_id: ID of the Application waiting for user input.
    """
    import logging
    import os

    from django.apps import apps

    Logger = logging.getLogger(__name__)

    # ------------------------------------------------------------------
    # 1. Resolve Telegram target chat ID
    # ------------------------------------------------------------------
    telegram_allowed_user_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID")

    chat_id: int | None = None

    if telegram_allowed_user_id:
        try:
            chat_id = int(telegram_allowed_user_id)
        except (TypeError, ValueError):
            Logger.warning(
                "[application] invalid TELEGRAM_ALLOWED_USER_ID=%r",
                telegram_allowed_user_id,
            )

    if chat_id is None:
        Logger.info(
            "[application] no valid TELEGRAM_ALLOWED_USER_ID; "
            "HITL question Telegram send deferred to webhook/poll flow."
        )
        return

    # ------------------------------------------------------------------
    # 2. Fetch PendingUserQuestion safely through the DB wrapper
    # ------------------------------------------------------------------
    PendingUserQuestion = apps.get_model(
        "notifications",
        "PendingUserQuestion",
    )

    try:
        pending_question = _run_db_operation(
            lambda: PendingUserQuestion.objects.filter(
                id=pending_question_id,
                application_id=application_id,
            ).first()
        )
    except Exception as exc:
        Logger.exception(
            "[application] failed to fetch pending HITL question "
            "id=%s application_id=%s: %s",
            pending_question_id,
            application_id,
            exc,
        )
        return

    if pending_question is None:
        Logger.warning(
            "[application] pending question %d not found for application %d",
            pending_question_id,
            application_id,
        )
        return

    # ------------------------------------------------------------------
    # 3. Build Telegram message
    # ------------------------------------------------------------------
    question_text = pending_question.question
    question_token = pending_question.question_token

    body = (
        "🤖 JobAgent Human-in-the-Loop Question\n\n"
        "Please answer the following question:\n"
        f"«{question_text}»\n\n"
        "Reply with the Question ID token:\n"
        f"{question_token} <your answer>\n\n"
        f"Example: {question_token} Yes\n\n"
        "— JobAgent"
    )

    # ------------------------------------------------------------------
    # 4. Send Telegram message
    # ------------------------------------------------------------------
    try:
        from apps.notifications.telegram_client import send_telegram_message

        send_telegram_message(
            chat_id=chat_id,
            body=body,
        )

        Logger.info(
            "[application] HITL question sent to Telegram "
            "chat=%d question_id=%d application_id=%d",
            chat_id,
            pending_question_id,
            application_id,
        )

    except Exception as exc:
        Logger.warning(
            "[application] failed to send HITL question to Telegram: %s",
            exc,
        )
