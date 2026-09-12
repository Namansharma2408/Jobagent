from __future__ import annotations

from enum import Enum


class ApplicationStatus(str, Enum):
    """Authoritative application status states."""

    DISCOVERED = "discovered"
    ELIGIBLE = "eligible"
    QUEUED = "queued"
    ATTEMPT_STARTED = "attempt_started"

    METHOD_CLASSIFIED = "method_classified"

    APPLICATION_OPENING = "application_opening"
    APPLICATION_OPENED = "application_opened"

    FORM_STEP_STARTED = "form_step_started"
    FORM_SCANNED = "form_scanned"
    FORM_RESOLVED = "form_resolved"
    FORM_FILLED = "form_filled"
    FORM_VALIDATED = "form_validated"
    FORM_TRANSITIONING = "form_transitioning"

    READY_TO_SUBMIT = "ready_to_submit"

    WAITING_FOR_USER = "waiting_for_user"

    READY_TO_RESUME = "ready_to_resume"

    SUBMIT_ATTEMPTED = "submit_attempted"
    SUBMITTED = "submitted"

    CONFIRMATION_WAIT = "confirmation_wait"
    CONFIRMED = "confirmed"
    NEEDS_REVIEW = "needs_review"

    SKIPPED = "skipped"
    FAILED = "failed"
    AUTH_REQUIRED = "auth_required"
    SECURITY_CHALLENGE = "security_challenge"
    MANUAL_INTERVENTION = "manual_intervention"
    JOB_UNAVAILABLE = "job_unavailable"
    UNKNOWN = "unknown"
    EXTERNAL_APPLICATION = "external_application"
    ALREADY_APPLIED = "already_applied"
    REJECTED_NON_REMOTE = "rejected_non_remote"
    STATE_MISMATCH = "state_mismatch"


class ApplicationMethod(str, Enum):
    EASY_APPLY = "easy_apply"
    EXTERNAL_APPLICATION = "external_application"
    APPLICATION_REDIRECT = "application_redirect"
    NO_APPLICATION = "no_application"
    JOB_UNAVAILABLE = "job_unavailable"
    AUTH_REQUIRED = "auth_required"
    SECURITY_CHALLENGE = "security_challenge"
    UNKNOWN = "unknown"


class FailureCategory(str, Enum):
    AUTH_FAILURE = "auth_failure"
    SECURITY_CHALLENGE = "security_challenge"
    JOB_UNAVAILABLE = "job_unavailable"
    APPLICATION_OPEN_FAILURE = "application_open_failure"
    STATE_TRANSITION_FAILURE = "state_transition_failure"
    FORM_SCAN_FAILURE = "form_scan_failure"
    FORM_RESOLUTION_FAILURE = "form_resolution_failure"
    FORM_FILL_FAILURE = "form_fill_failure"
    VALIDATION_FAILURE = "validation_failure"
    SUBMISSION_FAILURE = "submission_failure"
    CONFIRMATION_TIMEOUT = "confirmation_timeout"
    BROWSER_FAILURE = "browser_failure"
    CONFIGURATION_ERROR = "configuration_error"
    UNKNOWN_FAILURE = "unknown_failure"
    STATE_MISMATCH = "state_mismatch"


DEFAULT_CONFIG = {
    "target_confirmed_applications": 10,
    "max_attempts_per_run": 15,
    "max_applications_per_company": 3,
    "confirmation_timeout_ms": 15_000,
    "transition_timeout_ms": 8_000,
    "llm_timeout_ms": 10_000,
    "max_llm_calls_per_application": 5,
    "form_max_passes": 5,
    "max_agent_steps_per_job": 20,
    "job_open_timeout_ms": 30_000,
    "dialog_open_timeout_ms": 5_000,
    "ready_poll_interval_ms": 250,
    "confirmation_poll_interval_ms": 300,
    "inter_job_delay_s": (2.0, 5.0),
}


def validate_config(config: dict) -> None:
    """Validate configuration at startup."""
    target = config.get("target_confirmed_applications", 0)
    max_attempts = config.get("max_attempts_per_run", 0)
    per_company = config.get("max_jobs_per_company", config.get("max_applications_per_company", 0))

    if target <= 0:
        raise ValueError("target_confirmed_applications must be > 0")
    if max_attempts < target:
        raise ValueError(
            f"max_attempts_per_run ({max_attempts}) must be >= "
            f"target_confirmed_applications ({target})"
        )
    if per_company <= 0:
        raise ValueError("max_jobs_per_company must be > 0")
    if config.get("confirmation_timeout_ms", 0) <= 0:
        raise ValueError("confirmation_timeout_ms must be > 0")
    if config.get("transition_timeout_ms", 0) <= 0:
        raise ValueError("transition_timeout_ms must be > 0")
    if config.get("llm_timeout_ms", 0) <= 0:
        raise ValueError("llm_timeout_ms must be > 0")