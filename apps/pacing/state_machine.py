"""Explicit application state machine."""

from __future__ import annotations

from enum import Enum


class ApplicationState(str, Enum):
    DISCOVERED = "DISCOVERED"
    FILTERED = "FILTERED"
    QUEUED = "QUEUED"
    PREPARING = "PREPARING"
    READY = "READY"
    AWAITING_HUMAN_REVIEW = "AWAITING_HUMAN_REVIEW"
    SUBMITTING = "SUBMITTING"
    VERIFYING = "VERIFYING"
    SUBMITTED = "SUBMITTED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    RATE_LIMITED = "RATE_LIMITED"
    REQUIRES_VERIFICATION = "REQUIRES_VERIFICATION"
    REQUIRES_HUMAN = "REQUIRES_HUMAN"
    DUPLICATE = "DUPLICATE"
    UNKNOWN_SUBMISSION_STATE = "UNKNOWN_SUBMISSION_STATE"
    EXPIRED = "EXPIRED"


_TRANSITIONS: dict[ApplicationState, set[ApplicationState]] = {
    ApplicationState.DISCOVERED: {
        ApplicationState.FILTERED,
        ApplicationState.DUPLICATE,
        ApplicationState.FAILED,
        ApplicationState.QUEUED,
    },
    ApplicationState.FILTERED: {
        ApplicationState.QUEUED,
        ApplicationState.DUPLICATE,
        ApplicationState.FAILED,
    },
    ApplicationState.QUEUED: {
        ApplicationState.PREPARING,
        ApplicationState.DUPLICATE,
        ApplicationState.FAILED,
        ApplicationState.BLOCKED,
    },
    ApplicationState.PREPARING: {
        ApplicationState.READY,
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.RATE_LIMITED,
        ApplicationState.BLOCKED,
        ApplicationState.FAILED,
        ApplicationState.QUEUED,  # claim released / expired lease
        ApplicationState.EXPIRED,
    },
    ApplicationState.READY: {
        ApplicationState.AWAITING_HUMAN_REVIEW,
        ApplicationState.SUBMITTING,
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.BLOCKED,
        ApplicationState.FAILED,
    },
    ApplicationState.AWAITING_HUMAN_REVIEW: {
        ApplicationState.SUBMITTING,
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.BLOCKED,
        ApplicationState.FAILED,
    },
    ApplicationState.SUBMITTING: {
        ApplicationState.VERIFYING,
        ApplicationState.UNKNOWN_SUBMISSION_STATE,
        ApplicationState.REQUIRES_VERIFICATION,
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.RATE_LIMITED,
        ApplicationState.BLOCKED,
        ApplicationState.FAILED,
    },
    ApplicationState.VERIFYING: {
        ApplicationState.SUBMITTED,
        ApplicationState.UNKNOWN_SUBMISSION_STATE,
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.FAILED,
    },
    ApplicationState.SUBMITTED: set(),
    ApplicationState.FAILED: {
        ApplicationState.QUEUED,  # bounded retry only, enforced by caller
    },
    ApplicationState.BLOCKED: set(),
    ApplicationState.RATE_LIMITED: {
        ApplicationState.QUEUED,
        ApplicationState.BLOCKED,
    },
    ApplicationState.REQUIRES_VERIFICATION: {
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.BLOCKED,
    },
    ApplicationState.REQUIRES_HUMAN: {
        ApplicationState.QUEUED,
        ApplicationState.FAILED,
        ApplicationState.SUBMITTED,
    },
    ApplicationState.DUPLICATE: set(),
    ApplicationState.EXPIRED: {
        ApplicationState.QUEUED,  # resurrected only via explicit human action
    },
    ApplicationState.UNKNOWN_SUBMISSION_STATE: {
        ApplicationState.SUBMITTED,
        ApplicationState.REQUIRES_HUMAN,
        ApplicationState.FAILED,
    },
}

TERMINAL_STATES = {
    ApplicationState.SUBMITTED,
    ApplicationState.BLOCKED,
    ApplicationState.DUPLICATE,
}

HUMAN_REQUIRED_STATES = {
    ApplicationState.AWAITING_HUMAN_REVIEW,
    ApplicationState.REQUIRES_HUMAN,
    ApplicationState.REQUIRES_VERIFICATION,
    ApplicationState.UNKNOWN_SUBMISSION_STATE,
}


class InvalidTransitionError(ValueError):
    pass


def can_transition(
    source: ApplicationState, target: ApplicationState
) -> bool:
    return target in _TRANSITIONS.get(source, set())


def transition(
    source: ApplicationState, target: ApplicationState
) -> ApplicationState:
    if not can_transition(source, target):
        raise InvalidTransitionError(
            f"invalid transition {source.value} -> {target.value}"
        )
    return target
