from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from apps.applications.intelligence.workflow_state import (
    ApplicationWorkflowState,
    WorkflowStateTracker,
)
from apps.applications.intelligence.form_fingerprint import (
    FormFingerprint,
    compute_form_fingerprint,
)
from apps.applications.intelligence.adaptive_hints import (
    AdaptiveHints,
    create_adaptive_hints,
)
from apps.applications.patterns.matcher import PatternMatcher
from apps.applications.patterns.learning_adapter import (
    PatternLearningAdapter,
    LearningConfig,
)
from apps.applications.patterns.workflow_pattern import (
    WorkflowPatternTracker,
    TransitionType,
)
from apps.forms.scanner import FormSnapshot

if TYPE_CHECKING:
    from apps.applications.application import ApplicationResult
    from apps.applications.patterns.form_pattern import (
        FormPattern,
        PatternScope,
        PatternStatus,
    )


@dataclass
class ApplicationIntelligenceContext:
    application_id: str
    job_id: str = ""
    company: str = ""
    role_category: str | None = None
    workflow_tracker: WorkflowStateTracker | None = None
    pattern_learning: PatternLearningAdapter | None = None
    workflow_patterns: WorkflowPatternTracker | None = None
    current_hints: AdaptiveHints | None = None
    current_pattern: FormPattern | None = None
    current_fingerprint: FormFingerprint | None = None
    step_count: int = 0
    has_review: bool = False
    has_submit: bool = False
    started_at: float = field(default_factory=time.monotonic)
    metadata: dict[str, Any] = field(default_factory=dict)

    def transition_workflow(
        self,
        to_state: ApplicationWorkflowState,
        reason: str,
        **metadata,
    ) -> None:
        if self.workflow_tracker:
            self.workflow_tracker.transition(to_state, reason, **metadata)

    def record_step(
        self,
        state: ApplicationWorkflowState,
        fields_encountered: list[str],
        required_filled: int,
        optional_filled: int,
    ) -> None:
        if self.workflow_patterns:
            self.workflow_patterns.record_step(
                step_index=self.step_count,
                state=state,
                fields_encountered=fields_encountered,
                required_filled=required_filled,
                optional_filled=optional_filled,
            )

    def record_transition(
        self,
        from_step: int,
        to_step: int,
        transition_type: TransitionType,
        trigger: str,
        success: bool = True,
    ) -> None:
        if self.workflow_patterns:
            self.workflow_patterns.record_transition(
                from_step=from_step,
                to_step=to_step,
                transition_type=transition_type,
                trigger=trigger,
                success=success,
            )

    def complete(self, result: ApplicationResult) -> ApplicationWorkflowHistory | None:
        if self.workflow_tracker:
            success = result.status == "applied"
            terminal_reason = result.note
            history = self.workflow_tracker.complete(terminal_reason)

            if self.workflow_patterns:
                self.workflow_patterns.complete_workflow(success, terminal_reason)

            return history
        return None


class ApplicationIntelligence:
    def __init__(
        self,
        storage_path: str = "data/form_patterns.json",
        config: LearningConfig | None = None,
        enabled: bool = True,
    ):
        self.enabled = enabled
        self.matcher = PatternMatcher()
        self.learning_adapter = PatternLearningAdapter(
            self.matcher, config, storage_path
        )
        self.workflow_patterns = WorkflowPatternTracker()
        self._active_contexts: dict[str, ApplicationIntelligenceContext] = {}

    def start_application(
        self,
        job_id: str,
        company: str,
        role_category: str | None = None,
        application_id: str | None = None,
    ) -> ApplicationIntelligenceContext:
        if not self.enabled:
            return ApplicationIntelligenceContext(
                application_id=application_id or f"app_{uuid.uuid4().hex[:8]}",
                job_id=job_id,
                company=company,
                role_category=role_category,
            )

        app_id = application_id or f"app_{uuid.uuid4().hex[:8]}"
        ctx = ApplicationIntelligenceContext(
            application_id=app_id,
            job_id=job_id,
            company=company,
            role_category=role_category,
            workflow_tracker=WorkflowStateTracker(
                application_id=app_id,
                job_id=job_id,
                company=company,
                initial_state=ApplicationWorkflowState.DISCOVERED,
            ),
            pattern_learning=self.learning_adapter,
            workflow_patterns=self.workflow_patterns,
        )

        ctx.transition_workflow(
            ApplicationWorkflowState.QUEUED,
            "Application queued",
        )

        self.workflow_patterns.start_workflow(company, role_category)
        self._active_contexts[app_id] = ctx
        return ctx

    def on_job_opened(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.OPENED,
            "Job page loaded",
        )

    def on_easy_apply_detected(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.EASY_APPLY_DETECTED,
            "Easy Apply button detected",
        )

    def on_application_opening(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.APPLICATION_OPENING,
            "Easy Apply clicked, waiting for dialog",
        )

    def on_form_detected(
        self,
        ctx: ApplicationIntelligenceContext,
        snapshot: FormSnapshot,
        step_count: int = 1,
        has_review: bool = False,
        has_submit: bool = False,
    ) -> AdaptiveHints | None:
        if not self.enabled:
            return None

        ctx.transition_workflow(
            ApplicationWorkflowState.FORM_DETECTED,
            "Application form detected",
        )

        fingerprint = compute_form_fingerprint(
            snapshot, step_count, has_review, has_submit
        )
        ctx.current_fingerprint = fingerprint
        ctx.step_count = step_count
        ctx.has_review = has_review
        ctx.has_submit = has_submit

        matches = self.matcher.match(fingerprint, ctx.company, ctx.role_category)

        if matches:
            best_match = matches[0]
            ctx.current_pattern = best_match.pattern
            ctx.current_hints = create_adaptive_hints(
                best_match.pattern, best_match.confidence
            )
            self._emit_event("FORM_PATTERN_MATCH", ctx, best_match)
        else:
            ctx.current_hints = AdaptiveHints(is_fallback=True)
            self._emit_event("FORM_PATTERN_MISS", ctx, None)

        if ctx.workflow_patterns:
            fields_encountered = [f.question for f in snapshot.fields]
            required_filled = sum(1 for f in snapshot.fields if f.required and f.value)
            optional_filled = sum(1 for f in snapshot.fields if not f.required and f.value)
            ctx.record_step(
                state=ApplicationWorkflowState.FORM_DETECTED,
                fields_encountered=fields_encountered,
                required_filled=required_filled,
                optional_filled=optional_filled,
            )

        return ctx.current_hints

    def on_form_processing(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.FORM_PROCESSING,
            "Processing form fields",
        )

    def on_next_transition(
        self,
        ctx: ApplicationIntelligenceContext,
        success: bool = True,
    ) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.NEXT_TRANSITION,
            "Next button clicked",
            success=success,
        )
        ctx.step_count += 1
        if ctx.workflow_patterns:
            ctx.record_transition(
                from_step=ctx.step_count - 1,
                to_step=ctx.step_count,
                transition_type=TransitionType.NEXT if success else TransitionType.UNKNOWN,
                trigger="next_button",
                success=success,
            )

    def on_review(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.REVIEW,
            "Review page detected",
        )
        if ctx.workflow_patterns:
            ctx.record_transition(
                from_step=ctx.step_count,
                to_step=ctx.step_count + 1,
                transition_type=TransitionType.REVIEW,
                trigger="review_button",
                success=True,
            )

    def on_submit_ready(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.SUBMIT_READY,
            "Submit button available",
        )

    def on_submission_attempted(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.SUBMISSION_ATTEMPTED,
            "Submit button clicked",
        )
        if ctx.workflow_patterns:
            ctx.record_transition(
                from_step=ctx.step_count,
                to_step=ctx.step_count + 1,
                transition_type=TransitionType.SUBMIT,
                trigger="submit_button",
                success=True,
            )

    def on_confirmed(self, ctx: ApplicationIntelligenceContext) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.CONFIRMED,
            "Application confirmed",
        )

    def on_needs_review(self, ctx: ApplicationIntelligenceContext, reason: str) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.NEEDS_REVIEW,
            f"Needs review: {reason}",
        )

    def on_blocked(self, ctx: ApplicationIntelligenceContext, reason: str) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.BLOCKED,
            f"Blocked: {reason}",
        )

    def on_failed(self, ctx: ApplicationIntelligenceContext, reason: str) -> None:
        if not self.enabled:
            return
        ctx.transition_workflow(
            ApplicationWorkflowState.FAILED,
            f"Failed: {reason}",
        )

    def record_outcome(
        self,
        ctx: ApplicationIntelligenceContext,
        result: ApplicationResult,
        snapshot: FormSnapshot,
        transition_results: list[dict[str, Any]] | None = None,
        drift_detected: bool = False,
        drift_details: dict[str, Any] | None = None,
    ) -> None:
        if not self.enabled or not ctx.pattern_learning:
            return

        duration_ms = int((time.monotonic() - ctx.started_at) * 1000)
        ctx.pattern_learning.record_form_outcome(
            application_id=ctx.application_id,
            job_id=ctx.job_id,
            company=ctx.company,
            outcome=result.status,
            duration_ms=duration_ms,
            snapshot=snapshot,
            pattern_id=ctx.current_pattern.pattern_id if ctx.current_pattern else None,
            step_count=ctx.step_count,
            has_review=ctx.has_review,
            has_submit=ctx.has_submit,
            transition_results=transition_results,
            drift_detected=drift_detected,
            drift_details=drift_details,
        )

        if ctx.current_pattern:
            if result.status in ("applied", "confirmed"):
                ctx.current_pattern.record_success()
            else:
                ctx.current_pattern.record_failure()

            if drift_detected:
                ctx.current_pattern.record_drift()

    def get_hints(self, ctx: ApplicationIntelligenceContext) -> AdaptiveHints | None:
        return ctx.current_hints

    def get_workflow_history(self, ctx: ApplicationIntelligenceContext) -> dict[str, Any] | None:
        if ctx.workflow_tracker:
            return ctx.workflow_tracker.get_history().to_dict()
        return None

    def _emit_event(
        self,
        event_type: str,
        ctx: ApplicationIntelligenceContext,
        match: Any,
    ) -> None:
        try:
            from apps.observability.integration import get_current_context
            obs_ctx = get_current_context()
            if obs_ctx:
                obs_ctx.count(f"intelligence.{event_type.lower()}", 1)
                metadata = {
                    "application_id": ctx.application_id,
                    "job_id": ctx.job_id,
                    "company": ctx.company,
                }
                if match:
                    metadata["pattern_id"] = match.pattern.pattern_id
                    metadata["confidence"] = match.confidence
                    metadata["match_type"] = match.match_type
                obs_ctx.record(
                    f"intelligence.{event_type.lower()}",
                    0,
                    **metadata,
                )
        except Exception:
            pass

    def get_stats(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "active_applications": len(self._active_contexts),
            "learning_stats": self.learning_adapter.get_learning_stats(),
            "workflow_stats": self.workflow_patterns.get_stats(),
        }

    def shutdown(self) -> None:
        self.learning_adapter.save()


_global_intelligence: ApplicationIntelligence | None = None


def get_application_intelligence(
    storage_path: str = "data/form_patterns.json",
    config: LearningConfig | None = None,
    enabled: bool = True,
) -> ApplicationIntelligence:
    global _global_intelligence
    if _global_intelligence is None:
        _global_intelligence = ApplicationIntelligence(
            storage_path=storage_path,
            config=config,
            enabled=enabled,
        )
    return _global_intelligence