from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from apps.browser.detector import (
    detect_state,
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
    ) -> None:

        self.page = page
        self.profile = profile

        self.auto_submit = auto_submit
        self.external_applications = (
            external_applications
        )
        self.max_steps = max_steps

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

                return self._result(
                    "failed",
                    (
                        "State detection failed: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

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

                    return self._result(
                        "security_challenge",
                        "Security challenge detected.",
                    )

                # ==========================================
                # SUBMITTED
                # ==========================================

                if (
                    self.state
                    == WorkflowState.SUBMITTED
                ):

                    return self._result(
                        "applied",
                        "Application submission confirmed.",
                    )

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

                return self._result(
                    "failed",
                    (
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    ),
                )

        return self._result(
            "skipped",
            (
                "Maximum agent steps reached "
                f"({self.max_steps})."
            ),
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

        print(
            "[easy_apply] "
            "Looking for Easy Apply..."
        )

        # ----------------------------------------------------
        # Click Easy Apply
        # ----------------------------------------------------

        clicked = click_easy_apply(
            self.page
        )

        if not clicked:

            if self.external_applications:

                return self._result(
                    "external_application",
                    (
                        "Easy Apply unavailable; "
                        "external applications enabled."
                    ),
                )

            return self._result(
                "skipped",
                "Easy Apply not available.",
            )

        # ----------------------------------------------------
        # Latch application state immediately.
        #
        # click_easy_apply() already verifies the actual
        # Apply control and application opening.
        # ----------------------------------------------------

        self.easy_apply_open = True

        self.state = (
            WorkflowState.APPLICATION_FORM
        )

        self.previous_state = (
            WorkflowState.APPLICATION_FORM
        )

        print(
            "[easy_apply] Apply clicked."
        )

        # ----------------------------------------------------
        # Give the dynamic application UI a brief chance
        # to mount before the form engine scans it.
        # ----------------------------------------------------

        self.page.wait_for_timeout(
            300
        )

        print(
            "[agent] Easy Apply opened."
        )

        return None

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
                    self.page
                )
            )

        except RemoteOnlyRejection as rejection:

            print(
                f"[form] REJECTED: {rejection}"
            )

            return self._result(
                "rejected_non_remote",
                str(rejection),
            )

        result = engine_result.result

        print(
            f"[form] passes={result.passes} "
            f"fields={len(result.snapshot.fields)} "
            f"filled={result.filled} "
            f"remaining={len(result.unresolved)} "
            f"reason={result.stopped_reason}"
        )

        # ====================================================
        # No form fields
        # ====================================================

        if not result.snapshot.fields:

            return self._result(
                "needs_review",
                (
                    "Application dialog is open "
                    "but no form fields were detected."
                ),
            )

        # ====================================================
        # Unresolved fields
        # ====================================================

        if result.unresolved:

            print(
                "[form] Unresolved required fields:"
            )

            for field in result.unresolved:

                print(
                    f"[form]   - {field.question}"
                )

            return self._result(
                "needs_review",
                (
                    "Required form fields could "
                    "not be resolved."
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

            # ------------------------------------------------
            # Review click happened, but transition failed
            # ------------------------------------------------

            return self._result(
                "needs_review",
                (
                    "Review was clicked, but the final "
                    "submission state could not be verified."
                ),
            )
        # ====================================================
        # Next
        # ====================================================

        next_button = (
            self._safe_next()
        )

        if next_button is None:

            return self._result(
                "needs_review",
                (
                    "Form is complete, but "
                    "Next or Review could "
                    "not be detected."
                ),
            )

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

            return self._result(
                "skipped",
                "Repeated Next action blocked.",
            )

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

            return self._result(
                "failed",
                (
                    "Next click failed: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                ),
            )

        print(
            "[form] Next clicked. "
            "Waiting for transition..."
        )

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

            return self._handle_review()

        if transition == "submitted":

            self.state = WorkflowState.SUBMITTED

            return self._result(
                "applied",
                "Application submission confirmed.",
            )

        return self._result(
            "needs_review",
            (
                "Next was clicked but "
                "the form transition "
                "could not be verified."
            ),
        )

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

            return self._result(
                "needs_review",
                (
                    "Review page detected "
                    "but final submit control "
                    "was not found."
                ),
            )

        # ----------------------------------------------------
        # Manual mode
        # ----------------------------------------------------

        if not self.auto_submit:

            return self._result(
                "ready_to_submit",
                (
                    "Application reached review; "
                    "auto_submit is disabled."
                ),
            )

        # ----------------------------------------------------
        # Submit
        # ----------------------------------------------------

        try:

            submit.scroll_into_view_if_needed(
                timeout=3000
            )

            submit.click(
                timeout=10_000
            )

        except Exception as exc:

            return self._result(
                "failed",
                (
                    "Submit failed: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                ),
            )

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

                    return self._result(
                        "applied",
                        (
                            "Application "
                            "submitted successfully."
                        ),
                    )

            except Exception:
                pass

        return self._result(
            "needs_review",
            (
                "Submit was clicked "
                "but confirmation "
                "was not verified."
            ),
        )