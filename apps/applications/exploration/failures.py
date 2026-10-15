"""Consistent failure classification for application exploration."""

from __future__ import annotations

from enum import Enum


class ExplorationFailure(str, Enum):
    OK = "OK"
    NAVIGATION_FAILED = "NAVIGATION_FAILED"
    REDIRECT_FAILED = "REDIRECT_FAILED"
    FORM_NOT_FOUND = "FORM_NOT_FOUND"
    FORM_REVEAL_FAILED = "FORM_REVEAL_FAILED"
    FIELD_NOT_FOUND = "FIELD_NOT_FOUND"
    FIELD_NOT_FILLABLE = "FIELD_NOT_FILLABLE"
    QUESTION_UNRESOLVED = "QUESTION_UNRESOLVED"
    CONDITIONAL_FIELD_FAILED = "CONDITIONAL_FIELD_FAILED"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    UPLOAD_FAILED = "UPLOAD_FAILED"
    MULTI_STEP_NAVIGATION_FAILED = "MULTI_STEP_NAVIGATION_FAILED"
    FRAME_ACCESS_FAILED = "FRAME_ACCESS_FAILED"
    SHADOW_DOM_ACCESS_FAILED = "SHADOW_DOM_ACCESS_FAILED"
    NETWORK_FAILED = "NETWORK_FAILED"
    TIMEOUT = "TIMEOUT"
    UNSUPPORTED_CONTROL = "UNSUPPORTED_CONTROL"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"


def classify_exception(exc: BaseException) -> ExplorationFailure:
    name = type(exc).__name__.lower()
    text = f"{name} {exc}".lower()
    if "timeout" in text:
        return ExplorationFailure.TIMEOUT
    if "net::" in text or "network" in text or "connection reset" in text:
        return ExplorationFailure.NETWORK_FAILED
    if "frame" in text and ("detach" in text or "access" in text):
        return ExplorationFailure.FRAME_ACCESS_FAILED
    if "shadow" in text:
        return ExplorationFailure.SHADOW_DOM_ACCESS_FAILED
    if "navigat" in text:
        return ExplorationFailure.NAVIGATION_FAILED
    return ExplorationFailure.HUMAN_REVIEW_REQUIRED
