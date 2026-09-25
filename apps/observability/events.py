from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventStatus(str, Enum):
    OK = "ok"
    ERROR = "error"
    TIMEOUT = "timeout"
    SKIPPED = "skipped"
    PARTIAL = "partial"


class ErrorCode(str, Enum):
    NETWORK_ERROR = "NETWORK_ERROR"
    NAVIGATION_ERROR = "NAVIGATION_ERROR"
    AUTH_ERROR = "AUTH_ERROR"
    CHECKPOINT = "CHECKPOINT"
    CAPTCHA = "CAPTCHA"
    MFA = "MFA"
    DOM_CHANGED = "DOM_CHANGED"
    SCANNER_ERROR = "SCANNER_ERROR"
    LOCATOR_ERROR = "LOCATOR_ERROR"
    FORM_ERROR = "FORM_ERROR"
    RESOLUTION_ERROR = "RESOLUTION_ERROR"
    KNOWLEDGE_ERROR = "KNOWLEDGE_ERROR"
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_CONNECTION_ERROR = "LLM_CONNECTION_ERROR"
    LLM_INVALID_OUTPUT = "LLM_INVALID_OUTPUT"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    TRANSITION_TIMEOUT = "TRANSITION_TIMEOUT"
    CONFIRMATION_TIMEOUT = "CONFIRMATION_TIMEOUT"
    PERSISTENCE_ERROR = "PERSISTENCE_ERROR"
    UNKNOWN_ERROR = "UNKNOWN_ERROR"
    # Phase 0 granular taxonomy (canonical names live in
    # apps.observability.codes.ErrorCode; duplicated here for
    # backwards compatibility with existing imports).
    SCANNER_NO_DIALOG = "SCANNER_NO_DIALOG"
    SCANNER_EMPTY_FORM = "SCANNER_EMPTY_FORM"
    SCANNER_OUTSIDE_FORM_ELEMENT = "SCANNER_OUTSIDE_FORM_ELEMENT"
    SCANNER_BAD_LABEL = "SCANNER_BAD_LABEL"
    SCANNER_BAD_FIELD_KIND = "SCANNER_BAD_FIELD_KIND"
    SCANNER_UNSTABLE_FIELD_ID = "SCANNER_UNSTABLE_FIELD_ID"
    SCANNER_AMBIGUOUS_FIELD = "SCANNER_AMBIGUOUS_FIELD"
    SCANNER_TIMEOUT = "SCANNER_TIMEOUT"
    RESOLVER_NO_MATCH = "RESOLVER_NO_MATCH"
    RESOLVER_WEAK_MATCH = "RESOLVER_WEAK_MATCH"
    RESOLVER_WRONG_KIND_MATCH = "RESOLVER_WRONG_KIND_MATCH"
    RESOLVER_INVALID_ANSWER = "RESOLVER_INVALID_ANSWER"
    RESOLVER_AMBIGUOUS_CANDIDATE = "RESOLVER_AMBIGUOUS_CANDIDATE"
    RESOLVER_PROFILE_MATCH = "RESOLVER_PROFILE_MATCH"
    RESOLVER_KNOWLEDGE_MATCH = "RESOLVER_KNOWLEDGE_MATCH"
    RESOLVER_LLM_FALLBACK = "RESOLVER_LLM_FALLBACK"
    RESOLVER_RETRIEVAL_FAILED = "RESOLVER_RETRIEVAL_FAILED"
    EXECUTOR_LOCATOR_MISSING = "EXECUTOR_LOCATOR_MISSING"
    EXECUTOR_AMBIGUOUS_LOCATOR = "EXECUTOR_AMBIGUOUS_LOCATOR"
    EXECUTOR_FILL_FAILED = "EXECUTOR_FILL_FAILED"
    EXECUTOR_SELECT_FAILED = "EXECUTOR_SELECT_FAILED"
    EXECUTOR_RADIO_FAILED = "EXECUTOR_RADIO_FAILED"
    EXECUTOR_COMBOBOX_FAILED = "EXECUTOR_COMBOBOX_FAILED"
    EXECUTOR_FILE_UPLOAD_FAILED = "EXECUTOR_FILE_UPLOAD_FAILED"
    EXECUTOR_ALREADY_FILLED = "EXECUTOR_ALREADY_FILLED"
    VERIFY_VALUE_MISMATCH = "VERIFY_VALUE_MISMATCH"
    VERIFY_RADIO_MISMATCH = "VERIFY_RADIO_MISMATCH"
    VERIFY_SELECT_MISMATCH = "VERIFY_SELECT_MISMATCH"
    VERIFY_CHECKBOX_MISMATCH = "VERIFY_CHECKBOX_MISMATCH"
    VERIFY_COMBOBOX_MISMATCH = "VERIFY_COMBOBOX_MISMATCH"
    VERIFY_LOCATOR_MISSING = "VERIFY_LOCATOR_MISSING"
    TRANSITION_NO_CHANGE = "TRANSITION_NO_CHANGE"
    TRANSITION_UNEXPECTED_STATE = "TRANSITION_UNEXPECTED_STATE"
    EASY_APPLY_NOT_FOUND = "EASY_APPLY_NOT_FOUND"
    EASY_APPLY_DIALOG_NOT_FOUND = "EASY_APPLY_DIALOG_NOT_FOUND"
    DIALOG_OPEN_TIMEOUT = "DIALOG_OPEN_TIMEOUT"
    REVIEW_NOT_FOUND = "REVIEW_NOT_FOUND"
    SUBMIT_NOT_FOUND = "SUBMIT_NOT_FOUND"
    SUBMIT_AMBIGUOUS = "SUBMIT_AMBIGUOUS"
    SUBMISSION_UNCONFIRMED = "SUBMISSION_UNCONFIRMED"
    SUBMISSION_CONFIRMED = "SUBMISSION_CONFIRMED"
    HITL_CREATED = "HITL_CREATED"
    HITL_SENT = "HITL_SENT"
    HITL_FAILED = "HITL_FAILED"
    HITL_SKIPPED_NO_CHAT = "HITL_SKIPPED_NO_CHAT"
    KNOWLEDGE_RETRIEVAL_FAILED = "KNOWLEDGE_RETRIEVAL_FAILED"
    KNOWLEDGE_WEAK_MATCH = "KNOWLEDGE_WEAK_MATCH"
    KNOWLEDGE_VALIDATION_FAILED = "KNOWLEDGE_VALIDATION_FAILED"
    SEARCH_TIMEOUT = "SEARCH_TIMEOUT"
    NETWORK_UNAVAILABLE = "NETWORK_UNAVAILABLE"
    DB_ASYNC_CONTEXT = "DB_ASYNC_CONTEXT"
    DB_ID_TYPE_MISMATCH = "DB_ID_TYPE_MISMATCH"
    BATCH_MATH_ERROR = "BATCH_MATH_ERROR"


class ErrorSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class HealthState(str, Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"
    BLOCKED = "BLOCKED"
    STOPPED = "STOPPED"


@dataclass
class ObservabilityEvent:
    """Structured observability event - lightweight, no PII."""

    timestamp: float = field(default_factory=time.monotonic)
    run_id: str = ""
    application_id: str = ""
    job_id: str = ""
    stage: str = ""
    operation: str = ""
    duration_ms: int = 0
    status: EventStatus = EventStatus.OK
    error_code: ErrorCode | None = None
    error_severity: ErrorSeverity = ErrorSeverity.INFO
    error_message: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "run_id": self.run_id,
            "application_id": self.application_id,
            "job_id": self.job_id,
            "stage": self.stage,
            "operation": self.operation,
            "duration_ms": self.duration_ms,
            "status": self.status.value,
            "error_code": self.error_code.value if self.error_code else None,
            "error_severity": self.error_severity.value,
            "error_message": self.error_message,
            "metadata": self.metadata,
        }

    @classmethod
    def from_timing_context(
        cls,
        ctx,
        operation: str,
        duration_ms: int,
        status: EventStatus = EventStatus.OK,
        **metadata,
    ) -> ObservabilityEvent:
        return cls(
            run_id=ctx.run_id,
            application_id=ctx.app_id,
            job_id=ctx.job_id,
            stage=getattr(ctx, "stage", "") if hasattr(ctx, "stage") else "",
            operation=operation,
            duration_ms=duration_ms,
            status=status,
            metadata=metadata,
        )


@dataclass
class ComponentHealth:
    """Health state for a single component."""

    name: str
    state: HealthState = HealthState.HEALTHY
    last_error: str | None = None
    last_error_time: float = 0
    error_count: int = 0
    warning_count: int = 0
    last_check_time: float = field(default_factory=time.monotonic)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "state": self.state.value,
            "last_error": self.last_error,
            "last_error_time": self.last_error_time,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "last_check_time": self.last_check_time,
            "metadata": self.metadata,
        }


@dataclass
class HealthSnapshot:
    """Overall system health snapshot."""

    overall: HealthState = HealthState.HEALTHY
    components: dict[str, ComponentHealth] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.monotonic)

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall": self.overall.value,
            "components": {k: v.to_dict() for k, v in self.components.items()},
            "timestamp": self.timestamp,
        }