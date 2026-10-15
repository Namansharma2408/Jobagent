"""Error classification and retry policy decisions."""

from __future__ import annotations

from enum import Enum


class ErrorClass(str, Enum):
    TRANSIENT_NETWORK = "transient_network"
    RATE_LIMIT = "rate_limit"
    AUTHENTICATION = "authentication"
    CAPTCHA = "captcha"
    IDENTITY_VERIFICATION = "identity_verification"
    PROVIDER_RESTRICTION = "provider_restriction"
    INVALID_FORM = "invalid_form"
    UNKNOWN_FORM = "unknown_form"
    DUPLICATE = "duplicate"
    UNKNOWN = "unknown"


class RetryDecision(str, Enum):
    RETRY = "retry"
    BACKOFF_AND_RETRY = "backoff_and_retry"
    HUMAN_HANDOFF = "human_handoff"
    STOP_PROVIDER = "stop_provider"
    FIX_AND_RETRY = "fix_and_retry"
    MARK_DUPLICATE = "mark_duplicate"
    HUMAN_REVIEW = "human_review"


_DECISIONS = {
    ErrorClass.TRANSIENT_NETWORK: RetryDecision.RETRY,
    ErrorClass.RATE_LIMIT: RetryDecision.BACKOFF_AND_RETRY,
    ErrorClass.AUTHENTICATION: RetryDecision.HUMAN_HANDOFF,
    ErrorClass.CAPTCHA: RetryDecision.HUMAN_HANDOFF,
    ErrorClass.IDENTITY_VERIFICATION: RetryDecision.HUMAN_HANDOFF,
    ErrorClass.PROVIDER_RESTRICTION: RetryDecision.STOP_PROVIDER,
    ErrorClass.INVALID_FORM: RetryDecision.FIX_AND_RETRY,
    ErrorClass.UNKNOWN_FORM: RetryDecision.HUMAN_REVIEW,
    ErrorClass.DUPLICATE: RetryDecision.MARK_DUPLICATE,
    ErrorClass.UNKNOWN: RetryDecision.HUMAN_REVIEW,
}


def classify_error(exc: BaseException | None = None, *, reason: str = "") -> ErrorClass:
    text = f"{reason} {exc}".lower() if exc else reason.lower()
    if not text:
        return ErrorClass.UNKNOWN
    if any(t in text for t in ("captcha",)):
        return ErrorClass.CAPTCHA
    if any(t in text for t in ("identity verification", "verify your identity", "verification challenge")):
        return ErrorClass.IDENTITY_VERIFICATION
    if any(t in text for t in ("restricted", "suspended", "blocked", "abuse", "policy violation")):
        return ErrorClass.PROVIDER_RESTRICTION
    if any(t in text for t in ("429", "rate limit", "too many requests", "throttl")):
        return ErrorClass.RATE_LIMIT
    if any(t in text for t in ("login", "sign in", "unauthorized", "401", "403", "checkpoint", "auth")):
        return ErrorClass.AUTHENTICATION
    if any(t in text for t in ("duplicate", "already applied", "already submitted")):
        return ErrorClass.DUPLICATE
    if any(t in text for t in ("invalid", "required field", "form error", "validation")):
        return ErrorClass.INVALID_FORM
    if any(t in text for t in ("network", "timeout", "timed out", "connection", "navigation", "disconnected")):
        return ErrorClass.TRANSIENT_NETWORK
    if any(t in text for t in ("unknown form", "unexpected page", "cannot classify")):
        return ErrorClass.UNKNOWN_FORM
    return ErrorClass.UNKNOWN


def retry_decision(error_class: ErrorClass) -> RetryDecision:
    return _DECISIONS[error_class]


def is_retryable(error_class: ErrorClass) -> bool:
    return error_class in (
        ErrorClass.TRANSIENT_NETWORK,
        ErrorClass.RATE_LIMIT,
    )
