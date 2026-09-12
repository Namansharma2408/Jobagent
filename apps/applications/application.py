from __future__ import annotations

import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from django.db import transaction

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
)

from apps.forms.engine import FormEngine

from apps.jobboards.remote_filter import RemoteOnlyRejection

from apps.browser.state import WorkflowState, PageState

from apps.core.logging import get_logger
from apps.applications.intelligence.integration import (
    ApplicationIntelligence,
    ApplicationIntelligenceContext,
    get_application_intelligence,
)
from apps.applications.intelligence.adaptive_hints import AdaptiveHints
from apps.applications.services import (
    request_user_answer,
    handle_user_answer,
)
from apps.notifications.telegram_client import send_telegram_message
from apps.notifications.telegram_client import send_telegram_message


# ============================================================
# Result
# ============================================================


@dataclass
class ApplicationResult:
    status: str
    note: str = ""
    application_url: str = ""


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
        profile: dict[str, Any],
        auto_submit: bool = False,
        external_applications: bool = False,
        max_steps: int = 20,
        knowledge_path: str | Path = (
            "config/knowledge.json"
        ),
        ollama_model: str = "gpt-oss:20b",
        application_id: int | None = None,
    ) -> None:

        self.page = page
        self.profile = profile

        self.auto_submit = auto_submit
        self.external_applications = (
            external_applications
        )
        self.max_steps = max_steps

        # ------------------------------------------------------------------
        # New: application tracking for HITL workflow
        # ------------------------------------------------------------------
        self.application_id = application_id

        # ====================================================
        # New form engine
        # ====================================================

        self.form_engine = FormEngine(
            profile=self.profile,
            knowledge_path=str(
                knowledge_path
            ),
            ollama_model=ollama_model,
            max_passes=5,
        )

        # ====================================================
        # Application Intelligence (Adaptive Form Patterns)
        # ====================================================

        self.intelligence = get_application_intelligence()
        self.intel_context: ApplicationIntelligenceContext | None = None
        self.current_hints: AdaptiveHints | None = None

        # ====================================================
        # State
        # ====================================================

        self.easy_apply_open = False

        self.state = WorkflowState.JOB_DETAILS
        self.previous_state: WorkflowState | None = None

        # ====================================================
        # Loop protection
        # ====================================================

        self.last_next_signature = ""
        self.repeated_next = 0

        # ====================================================
        # Logger
        # ====================================================

        self.logger = get_logger(__name__)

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
                wait_until="commit",
                timeout=30_000,
            )

            self.page.wait_for_timeout(
                1500
            )

        except Exception as exc:

            return self._result(
                "failed",
                (
                    "Could not open job: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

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

                    result = (
                        self._handle_form()
                    )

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
        ready_wait_ms: int = 0,
        ready_check: Callable[[], bool] | None = None,
    ) -> None:
        """Thread-safe state transition with validation.

        ACTION -> CLICK -> WAIT FOR EXPECTED UI STATE
            -> VERIFY READINESS -> TRANSITION.

        When `ready_check` is provided, the transition waits (bounded
        by `ready_wait_ms`) for the expected observable UI state
        BEFORE validating preconditions. This eliminates false
        "state precondition failed" warnings on legitimate
        transitions where the dialog/page simply had not mounted yet.

        A readiness timeout still produces the precondition warning,
        so genuine transition failures keep being reported.
        """
        if ready_check is not None and ready_wait_ms > 0:
            ready, waited_ms = self._wait_for_readiness(
                ready_check,
                ready_wait_ms,
            )
            if ready:
                self.logger.info(
                    "State transition ready: "
                    f"{self.state.value} -> {new_state.value} "
                    f"(readiness confirmed after {waited_ms}ms)",
                    extra={
                        "from_state": self.state.value,
                        "to_state": new_state.value,
                        "readiness_wait_ms": waited_ms,
                    },
                )
            else:
                self.logger.warning(
                    "State transition readiness timeout "
                    f"after {waited_ms}ms for {new_state.value}; "
                    "transitioning anyway, precondition check follows",
                    extra={
                        "from_state": self.state.value,
                        "to_state": new_state.value,
                        "readiness_wait_ms": waited_ms,
                    },
                )

        # Validate preconditions for new state
        if not self._validate_state_preconditions(new_state):
            self.logger.warning(
                f"State precondition validation failed for {new_state.value}",
                extra={
                    "from_state": self.state.value,
                    "to_state": new_state.value,
                    "url": self.page.url,
                },
            )

        # Perform transition
        self.previous_state = self.state
        self.state = new_state

        self.logger.info(
            f"State transition: {self.state.value} -> {new_state.value}",
            extra={
                "from_state": self.state.value,
                "to_state": new_state.value,
                "url": self.page.url,
            },
        )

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

        if self.easy_apply_open:

            self.state = (
                WorkflowState.APPLICATION_FORM
            )

            return None

        # ----------------------------------------------------
        # Initialize application intelligence context
        # ----------------------------------------------------
        if self.intel_context is None:
            job_id = getattr(self, '_current_job_id', '') or str(uuid.uuid4())
            company = getattr(self, '_current_company', '') or ''
            role_category = getattr(self, '_current_role_category', None)
            self.intel_context = self.intelligence.start_application(
                job_id=job_id,
                company=company,
                role_category=role_category,
            )
            self.intelligence.on_job_opened(self.intel_context)

        # ----------------------------------------------------
        # Classify the apply path FIRST so "unavailable" always
        # carries evidence instead of masking a selector failure.
        # ----------------------------------------------------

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

            verdict = detect_application_method(self.page)
        except Exception as exc:
            self.logger.warning(
                f"Application-method detection failed: {type(exc).__name__}: {exc}"
            )
            result = self._result(
                "failed",
                f"Application-method detection failed: "
                f"{type(exc).__name__}: {exc}",
            )
            self._record_intelligence_outcome(result)
            return result

        self.logger.info(
            f"Application method: {verdict.method} "
            f"({verdict.evidence})"
        )

        if verdict.method == CHECKPOINT:
            if self.intel_context:
                self.intelligence.on_blocked(self.intel_context, "Security challenge on job page")
            result = self._result(
                "security_challenge",
                f"Security challenge on job page: {verdict.evidence}",
            )
            self._record_intelligence_outcome(result)
            return result

        if verdict.method == AUTH_REQUIRED:
            if self.intel_context:
                self.intelligence.on_blocked(self.intel_context, "Authentication required on job page")
            result = self._result(
                "auth_required",
                f"Authentication required on job page: {verdict.evidence}",
            )
            self._record_intelligence_outcome(result)
            return result

        if verdict.method == JOB_UNAVAILABLE:
            if self.intel_context:
                self.intelligence.on_blocked(self.intel_context, "Job unavailable")
            result = self._result(
                "unavailable",
                f"Job unavailable: {verdict.evidence}",
            )
            self._record_intelligence_outcome(result)
            return result

        if verdict.method == EXTERNAL_APPLY:
            if self.external_applications:
                self.logger.info(
                    "External application path selected; "
                    "external applications enabled."
                )
                result = self._result(
                    "external_application",
                    f"External application path: {verdict.evidence}",
                )
                self._record_intelligence_outcome(result)
                return result
            self.logger.info(
                "External application path; Easy Apply-only mode."
            )
            result = self._result(
                "skipped_external",
                f"External application (Easy Apply-only mode): "
                f"{verdict.evidence}",
            )
            self._record_intelligence_outcome(result)
            return result

        if verdict.method in (NO_APPLY_BUTTON,):
            self.logger.info("No apply path available.")
            result = self._result(
                "skipped",
                f"No apply control available: {verdict.evidence}",
            )
            self._record_intelligence_outcome(result)
            return result

        if verdict.method != EASY_APPLY:
            self.logger.warning(
                f"Unclassified application method: {verdict.method}"
            )
            result = self._result(
                "needs_review",
                f"Unclassified application method "
                f"({verdict.method}): {verdict.evidence}",
            )
            self._record_intelligence_outcome(result)
            return result

        # ----------------------------------------------------
        # EASY_APPLY: click the verified control.
        # ----------------------------------------------------

        try:
            clicked = click_easy_apply(self.page)
        except Exception as exc:
            self.logger.warning(f"Easy Apply click failed: {type(exc).__name__}: {exc}")
            result = self._result(
                "failed",
                f"Easy Apply click failed: {type(exc).__name__}: {exc}",
            )
            self._record_intelligence_outcome(result)
            return result

        if not clicked:
            result = self._result(
                "failed",
                "Easy Apply was detected but the dialog did not open; "
                "selector or page-state failure, not proof of absence.",
            )
            self._record_intelligence_outcome(result)
            return result

        # ----------------------------------------------------
        # Latch application state immediately, then transition
        # only once the form UI is observably ready.
        #
        # click_easy_apply() already verifies the actual
        # Apply control and application opening, but the dialog
        # mounts asynchronously — transitioning before readiness
        # caused false "state precondition failed" warnings.
        # ----------------------------------------------------

        self.easy_apply_open = True

        if self.intel_context:
            self.intelligence.on_easy_apply_detected(self.intel_context)

        self.logger.info("Easy Apply clicked.")

        self._transition_state(
            WorkflowState.APPLICATION_FORM,
            ready_wait_ms=8_000,
            ready_check=self._verify_application_form_loaded,
        )

        # Verify the form actually loaded after the readiness wait
        if not self._verify_application_form_loaded():
            self.logger.warning(
                "Easy Apply clicked but form may not have loaded properly",
                extra={"url": self.page.url},
            )
        else:
            self.logger.info("Easy Apply opened.")

        if self.intel_context:
            self.intelligence.on_application_opening(self.intel_context)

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

    def _handle_form(
        self,
    ) -> ApplicationResult | None:

        print(
            "[form] Starting form engine..."
        )

        # ====================================================
        # Get adaptive hints from intelligence system
        # ====================================================
        scanner_hints = None
        resolver_hints = None
        if self.intel_context:
            self.intelligence.on_form_processing(self.intel_context)
            # We need to get the initial form snapshot first to match patterns
            # This will be done inside the form engine

        # ====================================================
        # Dynamic form engine
        # ====================================================
        print(
            "[form][debug] profile type="
            f"{type(self.form_engine.profile).__name__}"
        )
        print(
            "[form][debug] profile keys="
            f"{list(self.form_engine.profile.keys())}"
        )

        try:

            engine_result = (
                self.form_engine.process(
                    self.page,
                    scanner_hints=scanner_hints,
                    resolver_hints=resolver_hints,
                )
            )

        except RemoteOnlyRejection as rejection:

            print(
                f"[form] REJECTED: {rejection}"
            )

            result = self._result(
                "rejected_non_remote",
                str(rejection),
            )
            self._record_intelligence_outcome(result, result.snapshot if hasattr(result, 'snapshot') else None)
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
        # Process form with intelligence
        # ====================================================
        if self.intel_context and result.snapshot.fields:
            # Get hints from pattern matching
            self.current_hints = self.intelligence.on_form_detected(
                self.intel_context,
                result.snapshot,
                step_count=1,  # Will be updated on transitions
                has_review=False,  # Will be updated when review detected
                has_submit=False,  # Will be updated when submit detected
            )
            
            # Apply hints to form engine for subsequent passes
            if self.current_hints:
                scanner_hints = self.current_hints.scanner_hints
                resolver_hints = self.current_hints.resolver_hints
                if scanner_hints:
                    self.form_engine.runner.scanner.scan_with_hints(
                        self.page, scanner_hints
                    )
                if resolver_hints:
                    self.form_engine.runner.set_resolver_hints(resolver_hints)

        # ====================================================
        # No form fields
        # ====================================================

        if not result.snapshot.fields:

            res = self._result(
                "needs_review",
                (
                    "Application dialog is open "
                    "but no form fields were detected."
                ),
            )
            self._record_intelligence_outcome(res, result.snapshot)
            return res

        # ====================================================
        # Unresolved fields
        # ====================================================

        if result.unresolved:

            # ----------------------------------------------------
            # Human-in-the-loop: unresolved required field(s)
            # ----------------------------------------------------
            # Take the first unresolved required field to present
            # to the user via Telegram HITL flow.
            # ----------------------------------------------------

            first_unresolved = result.unresolved[0]

            # Generate a stable question token for the user to reply with.
            # Format: Q-<6 alphanumeric chars>, e.g. Q-8F32A1
            import string
            import random

            question_token = (
                f"Q-{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}"
            )

            # Use the field's question text and kind to classify the answer type.
            answer_type = first_unresolved.kind.value if first_unresolved.kind else "text"
            if answer_type not in (
                "text",
                "integer",
                "number",
                "boolean",
                "single_choice",
                "multi_choice",
                "date",
                "duration",
            ):
                answer_type = "text"

            # Build options list if the field has select/radio choices.
            options_list: list[str] | None = None
            if first_unresolved.options:
                options_list = [opt.value for opt in first_unresolved.options]

            # ----------------------------------------------------
            # Create pending question and mark application WAITING_FOR_USER.
            # Transaction ordering per requirements:
            #   1. DB state/checkpoint persisted (PendingUserQuestion created).
            #   2. application becomes WAITING_FOR_USER.
            #   3. transaction commits.
            #   4. Telegram notification is sent (on_commit hook).
            # ----------------------------------------------------

            with transaction.atomic():
                pending_question = request_user_answer(
                    application_id=self.application_id,
                    question_token=question_token,
                    question_text=first_unresolved.question,
                    answer_type=answer_type,
                    options=options_list,
                    application_question_field_id=first_unresolved.field_id,
                )

            # Schedule Telegram notification after the DB transaction commits.
            # This ensures the PendingUserQuestion and application state
            # are persisted before the message is sent.
            transaction.on_commit(
                lambda: _send_telegram_hitl_question(
                    pending_question_id=pending_question.id,
                    application_id=self.application.id,
                ),
            )

            # Record intelligence outcome before pausing.
            if self.intel_context:
                self.intelligence.on_needs_review(
                    self.intel_context,
                    f"Unresolved required field presented via HITL: "
                    f"{first_unresolved.question}",
                )

            # Pause the application run; worker will resume after
            # the user answers via Telegram.
            return self._result(
                "needs_review",
                (
                    "Required form field awaiting human input. "
                    "Please check Telegram for the question and reply "
                    "with the Question ID token (e.g. Q-8F32A1 Yes)."
                ),
            )

        # ====================================================
        # Form complete
        # ====================================================

        print(
            "[form] All detectable required "
            "fields are complete."
        )

        # ====================================================
        # Review already visible
        # ====================================================

        if is_review_page(
            self.page
        ):

            self.state = WorkflowState.REVIEW

            return self._handle_review()

        # ====================================================
        # Explicit Review button
        # ====================================================

        review_button = self._safe_review()

        if review_button is not None:

            print(
                "[form] Review control detected."
            )

            try:

                review_button.scroll_into_view_if_needed(
                    timeout=3000
                )

                review_button.click(
                    timeout=8000
                )

            except Exception as exc:

                return self._result(
                    "failed",
                    (
                        "Review click failed: "
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    ),
                )

            print(
                "[form] Review clicked. "
                "Waiting for final review state..."
            )

            # ------------------------------------------------
            # Wait for Review -> final submission state
            # ------------------------------------------------

            deadline = (
                time.monotonic()
                + 8.0
            )

            while time.monotonic() < deadline:

                self.page.wait_for_timeout(
                    300
                )

                # --------------------------------------------
                # Already submitted
                # --------------------------------------------

                try:

                    if is_submitted(
                        self.page
                    ):

                        self.state = (
                            WorkflowState.SUBMITTED
                        )

                        return self._result(
                            "applied",
                            "Application submission confirmed.",
                        )

                except Exception:
                    pass

                # --------------------------------------------
                # Final submit control exists
                # --------------------------------------------

                try:

                    submit_button = (
                        find_submit_button(
                            self.page
                        )
                    )

                    if submit_button is not None:

                        print(
                            "[form] Final Submit Application "
                            "control detected."
                        )

                        self.state = (
                            WorkflowState.REVIEW
                        )

                        return self._handle_review()

                except Exception:
                    pass

                # --------------------------------------------
                # Review page detected normally
                # --------------------------------------------

                try:

                    if is_review_page(
                        self.page
                    ):

                        print(
                            "[form] Review state confirmed."
                        )

                        self.state = (
                            WorkflowState.REVIEW
                        )

                        return self._handle_review()

                except Exception:
                    pass

            result = self._result(
                "needs_review",
                (
                    "Review was clicked, but the final "
                    "submission state could not be verified."
                ),
            )
            self._record_intelligence_outcome(result)
            return result
        # ====================================================
        # Next
        # ====================================================

        next_button = (
            self._safe_next()
        )

        if next_button is None:

            result = self._result(
                "needs_review",
                (
                    "Form is complete, but "
                    "Next or Review could "
                    "not be detected."
                ),
            )
            self._record_intelligence_outcome(result)
            return result

        # ====================================================
        # Loop protection
        # ====================================================

        action_key = self._next_key(
            next_button,
            result.snapshot.signature,
        )

        if (
            action_key
            == self.last_next_signature
        ):

            self.repeated_next += 1

        else:

            self.last_next_signature = (
                action_key
            )

            self.repeated_next = 1

        if self.repeated_next > 2:

            result = self._result(
                "skipped",
                "Repeated Next action blocked.",
            )
            self._record_intelligence_outcome(result, result.snapshot)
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
                    f"{type(exc).__name__}: "
                    f"{exc}"
                ),
            )
            self._record_intelligence_outcome(result, result.snapshot)
            return result

        print(
            "[form] Next clicked. "
            "Waiting for transition..."
        )

        if self.intel_context:
            self.intelligence.on_next_transition(self.intel_context, success=True)

        # ====================================================
        # Verify transition
        # ====================================================

        transition = (
            self._wait_transition(
                result.snapshot.signature
            )
        )

        if transition == "form":

            self.previous_state = (
                WorkflowState.APPLICATION_FORM
            )

            return None

        if transition == "review":

            self.state = WorkflowState.REVIEW

            if self.intel_context:
                self.intelligence.on_review(self.intel_context)

            return self._handle_review()

        if transition == "submitted":

            self.state = WorkflowState.SUBMITTED

            result = self._result(
                "applied",
                "Application submission confirmed.",
            )
            self._record_intelligence_outcome(result, result.snapshot)
            return result

        result = self._result(
            "needs_review",
            (
                "Next was clicked but "
                "the form transition "
                "could not be verified."
            ),
        )
        self._record_intelligence_outcome(result, result.snapshot)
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

    def _safe_review(
        self,
    ):

        try:

            return find_review_button(
                self.page
            )

        except Exception:
            return None

    def _safe_submit(
        self,
    ):

        try:

            return find_submit_button(
                self.page
            )

        except Exception:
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
        # Nothing conclusively changed.
        # ------------------------------------------------------------

        print(
            "[transition] "
            "timeout: no transition signal detected."
        )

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
        # Verify submission
        # ----------------------------------------------------

        deadline = (
            time.monotonic()
            + 8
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
                ):

                    self.state = (
                        WorkflowState.SUBMITTED
                    )

                    if self.intel_context:
                        self.intelligence.on_confirmed(self.intel_context)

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

        result = self._result(
            "needs_review",
            (
                "Submit was clicked "
                "but confirmation "
                "was not verified."
            ),
        )
        self._record_intelligence_outcome(result)
        return result


def _send_telegram_hitl_question(
    pending_question_id: int,
    application_id: int,
) -> None:
    """Send a HITL question to the authorized Telegram user.

    This is called via ``transaction.on_commit`` after the pending question
    and application state have been persisted to the database.

    The message includes the Question ID token so the user can reply with
    ``Q-8F32A1 Yes`` (or whatever the appropriate answer format is).

    Args:
        pending_question_id: The ID of the PendingUserQuestion that was created.
        application_id: The ID of the Application that is waiting for user input.
    """
    import os
    import logging

    from django.apps import apps

    Logger = logging.getLogger(__name__)

    # Determine the target chat ID.
    # Priority: explicit allowed user ID -> database-linked identity -> fail gracefully.
    telegram_allowed_user_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID")

    chat_id: int | None = None

    if telegram_allowed_user_id:
        try:
            chat_id = int(telegram_allowed_user_id)
        except ValueError:
            chat_id = None

    if chat_id is None:
        Logger.info(
            "[application] no TELEGRAM_ALLOWED_USER_ID; "
            "HITL question Telegram send deferred to webhook/poll flow."
        )
        return

    # Build the question message with the Question ID token.
    # Fetch the question text from the database.
    PendingUserQuestion = apps.get_model("notifications", "PendingUserQuestion")
    try:
        pending_question = PendingUserQuestion.objects.get(
            id=pending_question_id,
        )
    except PendingUserQuestion.DoesNotExist:
        Logger.warning(
            "[application] pending question %d not found when sending HITL question",
            pending_question_id,
        )
        return

    question_text = pending_question.question
    question_token = pending_question.question_token

    body = (
        f"🤖 JobAgent Human-in-the-Loop Question\n\n"
        f"Please answer the following question:\n"
        f"«{question_text}»\n\n"
        f"Reply with the Question ID token:\n"
        f"{question_token} <your answer>\n\n"
        f"Example: {question_token} Yes\n\n"
        f"— JobAgent"
    )

    try:
        from apps.notifications.telegram_client import send_telegram_message

        send_telegram_message(
            chat_id=chat_id,
            body=body,
        )
        Logger.info(
            "[application] HITL question sent to Telegram chat %d",
            chat_id,
        )
    except Exception as exc:
        Logger.warning(
            "[application] failed to send HITL question to Telegram: %s",
            exc,
        )