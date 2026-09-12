from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ApplicationWorkflowState(str, Enum):
    DISCOVERED = "discovered"
    QUEUED = "queued"
    OPENING_JOB = "opening_job"
    OPENED = "opened"
    EASY_APPLY_DETECTED = "easy_apply_detected"
    APPLICATION_OPENING = "application_opening"
    FORM_DETECTED = "form_detected"
    FORM_PROCESSING = "form_processing"
    NEXT_TRANSITION = "next_transition"
    REVIEW = "review"
    SUBMIT_READY = "submit_ready"
    SUBMISSION_ATTEMPTED = "submission_attempted"
    CONFIRMING = "confirming"
    CONFIRMED = "confirmed"
    NEEDS_REVIEW = "needs_review"
    SKIPPED = "skipped"
    BLOCKED = "blocked"
    FAILED = "failed"
    SUBMISSION_UNCERTAIN = "submission_uncertain"
    EXTERNAL_APPLICATION = "external_application"
    AUTH_REQUIRED = "auth_required"
    SECURITY_CHALLENGE = "security_challenge"
    JOB_UNAVAILABLE = "job_unavailable"
    NO_APPLY_PATH = "no_apply_path"


TERMINAL_STATES = {
    ApplicationWorkflowState.CONFIRMED,
    ApplicationWorkflowState.SKIPPED,
    ApplicationWorkflowState.NEEDS_REVIEW,
    ApplicationWorkflowState.BLOCKED,
    ApplicationWorkflowState.FAILED,
    ApplicationWorkflowState.SUBMISSION_UNCERTAIN,
    ApplicationWorkflowState.EXTERNAL_APPLICATION,
    ApplicationWorkflowState.AUTH_REQUIRED,
    ApplicationWorkflowState.SECURITY_CHALLENGE,
    ApplicationWorkflowState.JOB_UNAVAILABLE,
    ApplicationWorkflowState.NO_APPLY_PATH,
}

SUCCESS_STATES = {ApplicationWorkflowState.CONFIRMED}

REVIEW_REQUIRED_STATES = {
    ApplicationWorkflowState.NEEDS_REVIEW,
    ApplicationWorkflowState.SUBMISSION_UNCERTAIN,
}

FAILURE_STATES = {
    ApplicationWorkflowState.BLOCKED,
    ApplicationWorkflowState.FAILED,
    ApplicationWorkflowState.SECURITY_CHALLENGE,
    ApplicationWorkflowState.AUTH_REQUIRED,
    ApplicationWorkflowState.JOB_UNAVAILABLE,
    ApplicationWorkflowState.NO_APPLY_PATH,
}

SKIP_STATES = {
    ApplicationWorkflowState.SKIPPED,
    ApplicationWorkflowState.EXTERNAL_APPLICATION,
}


@dataclass
class StateTransition:
    from_state: ApplicationWorkflowState
    to_state: ApplicationWorkflowState
    reason: str
    timestamp: float = field(default_factory=time.monotonic)
    duration_ms: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_state": self.from_state.value,
            "to_state": self.to_state.value,
            "reason": self.reason,
            "timestamp": self.timestamp,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }


@dataclass
class ApplicationWorkflowHistory:
    application_id: str
    job_id: str = ""
    company: str = ""
    initial_state: ApplicationWorkflowState = ApplicationWorkflowState.DISCOVERED
    current_state: ApplicationWorkflowState = ApplicationWorkflowState.DISCOVERED
    transitions: list[StateTransition] = field(default_factory=list)
    started_at: float = field(default_factory=time.monotonic)
    ended_at: float | None = None
    terminal_reason: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_transition(
        self,
        from_state: ApplicationWorkflowState,
        to_state: ApplicationWorkflowState,
        reason: str,
        duration_ms: int = 0,
        **metadata,
    ) -> None:
        transition = StateTransition(
            from_state=from_state,
            to_state=to_state,
            reason=reason,
            duration_ms=duration_ms,
            metadata=metadata,
        )
        self.transitions.append(transition)
        self.current_state = to_state

    def end(self, terminal_reason: str = "") -> None:
        self.ended_at = time.monotonic()
        self.terminal_reason = terminal_reason

    def is_terminal(self) -> bool:
        return self.current_state in TERMINAL_STATES

    def is_success(self) -> bool:
        return self.current_state in SUCCESS_STATES

    def needs_review(self) -> bool:
        return self.current_state in REVIEW_REQUIRED_STATES

    def is_failure(self) -> bool:
        return self.current_state in FAILURE_STATES

    def is_skipped(self) -> bool:
        return self.current_state in SKIP_STATES

    def get_duration_ms(self) -> int | None:
        if self.ended_at is None:
            return None
        return int((self.ended_at - self.started_at) * 1000)

    def get_state_path(self) -> list[str]:
        path = [self.initial_state.value]
        for t in self.transitions:
            path.append(t.to_state.value)
        return path

    def to_dict(self) -> dict[str, Any]:
        return {
            "application_id": self.application_id,
            "job_id": self.job_id,
            "company": self.company,
            "initial_state": self.initial_state.value,
            "current_state": self.current_state.value,
            "transitions": [t.to_dict() for t in self.transitions],
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "duration_ms": self.get_duration_ms(),
            "terminal_reason": self.terminal_reason,
            "is_terminal": self.is_terminal(),
            "is_success": self.is_success(),
            "needs_review": self.needs_review(),
            "is_failure": self.is_failure(),
            "is_skipped": self.is_skipped(),
            "state_path": self.get_state_path(),
            "metadata": self.metadata,
        }


class WorkflowStateTracker:
    def __init__(
        self,
        application_id: str,
        job_id: str = "",
        company: str = "",
        initial_state: ApplicationWorkflowState = ApplicationWorkflowState.DISCOVERED,
    ):
        self.history = ApplicationWorkflowHistory(
            application_id=application_id,
            job_id=job_id,
            company=company,
            initial_state=initial_state,
            current_state=initial_state,
        )
        self._last_transition_time = time.monotonic()

    def transition(
        self,
        to_state: ApplicationWorkflowState,
        reason: str,
        **metadata,
    ) -> StateTransition:
        now = time.monotonic()
        duration_ms = int((now - self._last_transition_time) * 1000)
        self._last_transition_time = now

        self.history.add_transition(
            from_state=self.history.current_state,
            to_state=to_state,
            reason=reason,
            duration_ms=duration_ms,
            **metadata,
        )
        return self.history.transitions[-1]

    def complete(
        self,
        terminal_reason: str = "",
    ) -> ApplicationWorkflowHistory:
        self.history.end(terminal_reason)
        return self.history

    def get_history(self) -> ApplicationWorkflowHistory:
        return self.history