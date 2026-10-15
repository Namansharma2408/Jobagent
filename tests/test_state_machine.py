import pytest

from apps.pacing.state_machine import (
    ApplicationState,
    InvalidTransitionError,
    can_transition,
    transition,
)


def test_discovery_to_queued_allowed():
    assert can_transition(ApplicationState.DISCOVERED, ApplicationState.QUEUED)


def test_preparing_to_expired_allowed():
    assert can_transition(ApplicationState.PREPARING, ApplicationState.EXPIRED)


def test_applied_like_terminal_states_do_not_cycle():
    assert not can_transition(
        ApplicationState.SUBMITTED, ApplicationState.QUEUED
    )
    assert not can_transition(
        ApplicationState.SUBMITTED, ApplicationState.SUBMITTING
    )


def test_unknown_submission_only_manual_recovery():
    assert can_transition(
        ApplicationState.UNKNOWN_SUBMISSION_STATE,
        ApplicationState.REQUIRES_HUMAN,
    )
    assert not can_transition(
        ApplicationState.UNKNOWN_SUBMISSION_STATE,
        ApplicationState.QUEUED,
    )


def test_invalid_transition_raises():
    with pytest.raises(InvalidTransitionError):
        transition(ApplicationState.SUBMITTED, ApplicationState.DISCOVERED)
