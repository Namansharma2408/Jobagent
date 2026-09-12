from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from apps.core.logging import get_logger, log_exception


class FailureClass(str, Enum):
    """Classification of failure types for retry policy."""
    TRANSIENT = "transient"
    PERMANENT = "permanent"
    SECURITY_BLOCKED = "security_blocked"
    DATA_RELATED = "data_related"
    INFRASTRUCTURE = "infrastructure"
    UNKNOWN = "unknown"


class FailureReason(str, Enum):
    """Specific failure reasons for classification."""
    # Transient
    NETWORK_INTERRUPTION = "network_interruption"
    TEMPORARY_NAVIGATION_TIMEOUT = "temporary_navigation_timeout"
    BROWSER_DISCONNECT = "browser_disconnect"
    TEMPORARY_LLM_CONNECTION_ISSUE = "temporary_llm_connection_issue"
    PAGE_LOAD_TIMEOUT = "page_load_timeout"
    LOCATOR_TIMEOUT = "locator_timeout"
    DOM_MUTATION = "dom_mutation"
    
    # Permanent
    INVALID_REQUIRED_ANSWER = "invalid_required_answer"
    AMBIGUOUS_SUBMIT = "ambiguous_submit"
    KNOWLEDGE_CORRUPTION = "knowledge_corruption"
    
    # Security-blocked
    CAPTCHA = "captcha"
    MFA = "mfa"
    CHECKPOINT = "checkpoint"
    
    # Data-related
    MISSING_PROFILE_FIELD = "missing_profile_field"
    INVALID_SELECT_OPTION = "invalid_select_option"
    FILE_NOT_FOUND = "file_not_found"
    
    # Infrastructure
    BROWSER_PROCESS_EXITED = "browser_process_exited"
    BROWSER_CONTEXT_CLOSED = "browser_context_closed"
    PAGE_CLOSED = "page_closed"
    LLM_SERVICE_UNAVAILABLE = "llm_service_unavailable"
    KNOWLEDGE_STORE_READ_FAILURE = "knowledge_store_read_failure"
    KNOWLEDGE_STORE_WRITE_FAILURE = "knowledge_store_write_failure"
    
    # Session/auth
    SESSION_EXPIRED = "session_expired"
    AUTH_REQUIRED = "auth_required"
    
    # Submission uncertainty
    SUBMISSION_UNCERTAIN = "submission_uncertain"
    
    # Stuck
    STUCK_OPERATION = "stuck_operation"
    
    # Unknown
    UNCLASSIFIED = "unclassified"


@dataclass
class FailureInfo:
    """Structured failure information."""
    failure_class: FailureClass
    reason: FailureReason
    message: str
    timestamp: float = field(default_factory=time.time)
    retry_count: int = 0
    max_retries: int = 0
    backoff_ms: int = 0
    recoverable: bool = False
    terminal: bool = False
    context: dict[str, Any] = field(default_factory=dict)
    exception: Optional[Exception] = None


# Classification rules
TRANSIENT_REASONS = {
    FailureReason.NETWORK_INTERRUPTION,
    FailureReason.TEMPORARY_NAVIGATION_TIMEOUT,
    FailureReason.BROWSER_DISCONNECT,
    FailureReason.TEMPORARY_LLM_CONNECTION_ISSUE,
    FailureReason.PAGE_LOAD_TIMEOUT,
    FailureReason.LOCATOR_TIMEOUT,
    FailureReason.DOM_MUTATION,
}

PERMANENT_REASONS = {
    FailureReason.INVALID_REQUIRED_ANSWER,
    FailureReason.AMBIGUOUS_SUBMIT,
    FailureReason.KNOWLEDGE_CORRUPTION,
}

SECURITY_BLOCKED_REASONS = {
    FailureReason.CAPTCHA,
    FailureReason.MFA,
    FailureReason.CHECKPOINT,
}

DATA_RELATED_REASONS = {
    FailureReason.MISSING_PROFILE_FIELD,
    FailureReason.INVALID_SELECT_OPTION,
    FailureReason.FILE_NOT_FOUND,
}

INFRASTRUCTURE_REASONS = {
    FailureReason.BROWSER_PROCESS_EXITED,
    FailureReason.BROWSER_CONTEXT_CLOSED,
    FailureReason.PAGE_CLOSED,
    FailureReason.LLM_SERVICE_UNAVAILABLE,
    FailureReason.KNOWLEDGE_STORE_READ_FAILURE,
    FailureReason.KNOWLEDGE_STORE_WRITE_FAILURE,
}

SESSION_REASONS = {
    FailureReason.SESSION_EXPIRED,
    FailureReason.AUTH_REQUIRED,
}

SUBMISSION_UNCERTAIN_REASONS = {
    FailureReason.SUBMISSION_UNCERTAIN,
}

STUCK_REASONS = {
    FailureReason.STUCK_OPERATION,
}


def classify_failure(
    exc: Exception | None = None,
    reason: FailureReason | None = None,
    message: str = "",
    context: dict[str, Any] | None = None,
) -> FailureInfo:
    """Classify a failure and return structured info."""
    
    if reason is None:
        reason = _infer_reason(exc, message)
    
    failure_class = _classify_reason(reason)
    
    recoverable = failure_class in (FailureClass.TRANSIENT, FailureClass.INFRASTRUCTURE)
    terminal = failure_class in (
        FailureClass.PERMANENT,
        FailureClass.SECURITY_BLOCKED,
        FailureClass.DATA_RELATED,
    ) or reason in SUBMISSION_UNCERTAIN_REASONS
    
    return FailureInfo(
        failure_class=failure_class,
        reason=reason,
        message=message or str(exc) if exc else "Unknown failure",
        retry_count=0,
        max_retries=_get_max_retries(failure_class),
        backoff_ms=_get_initial_backoff(failure_class),
        recoverable=recoverable,
        terminal=terminal,
        context=context or {},
        exception=exc,
    )


def _infer_reason(exc: Exception | None, message: str) -> FailureReason:
    """Infer failure reason from exception and message."""
    if exc is None:
        return FailureReason.UNCLASSIFIED
    
    exc_type = type(exc).__name__
    exc_msg = str(exc).lower()
    msg_lower = message.lower()
    combined = f"{exc_type} {exc_msg} {msg_lower}"
    
    # Submission uncertainty - check first as it's very specific
    if "submit" in combined and ("uncertain" in combined or "confirm" in combined or "timeout" in combined):
        return FailureReason.SUBMISSION_UNCERTAIN
    
    # Security challenges - check early
    if any(term in combined for term in ["captcha", "recaptcha", "hcaptcha", "turnstile"]):
        return FailureReason.CAPTCHA
    if any(term in combined for term in ["mfa", "2fa", "otp", "one-time", "verification code", "two-factor"]):
        return FailureReason.MFA
    if any(term in combined for term in ["checkpoint", "challenge", "verify it's you", "unusual activity", "security check", "identity verification"]):
        return FailureReason.CHECKPOINT
    
    # Session/auth
    if any(term in combined for term in ["session", "login", "auth", "credential", "unauthorized", "401", "403"]):
        if "expired" in combined or "invalid" in combined:
            return FailureReason.SESSION_EXPIRED
        return FailureReason.AUTH_REQUIRED
    
    # LLM issues - check before generic timeout
    if any(term in combined for term in ["ollama", "llm", "model"]):
        if "timeout" in combined or "connection" in combined:
            return FailureReason.TEMPORARY_LLM_CONNECTION_ISSUE
        return FailureReason.LLM_SERVICE_UNAVAILABLE
    
    # Knowledge store issues
    if any(term in combined for term in ["knowledge", "json", "database", "sqlite"]):
        if "read" in combined or "load" in combined:
            return FailureReason.KNOWLEDGE_STORE_READ_FAILURE
        if "write" in combined or "save" in combined:
            return FailureReason.KNOWLEDGE_STORE_WRITE_FAILURE
        return FailureReason.KNOWLEDGE_CORRUPTION
    
    # Locator timeout - check before generic timeout
    if "locator" in combined and "timeout" in combined:
        return FailureReason.LOCATOR_TIMEOUT
    
    # Browser/connection issues
    if any(term in combined for term in [
        "timeout", "timed out", "connection", "disconnect", 
        "target closed", "context closed", "browser closed",
        "page closed", "process exited", "crash"
    ]):
        if "navigation" in combined or "goto" in combined or "network" in combined:
            return FailureReason.TEMPORARY_NAVIGATION_TIMEOUT
        if "target closed" in combined:
            return FailureReason.BROWSER_DISCONNECT
        if "disconnect" in combined:
            return FailureReason.BROWSER_DISCONNECT
        if "context" in combined and "close" in combined:
            return FailureReason.BROWSER_CONTEXT_CLOSED
        if "browser" in combined and ("close" in combined or "crash" in combined or "exited" in combined):
            return FailureReason.BROWSER_PROCESS_EXITED
        if "page" in combined and ("close" in combined or "crash" in combined):
            return FailureReason.PAGE_CLOSED
        return FailureReason.NETWORK_INTERRUPTION
    
    # Data issues
    if any(term in combined for term in ["file not found", "no such file", "missing file"]):
        return FailureReason.FILE_NOT_FOUND
    if any(term in combined for term in ["option not found", "select option", "invalid option"]):
        return FailureReason.INVALID_SELECT_OPTION
    if "invalid required answer" in combined:
        return FailureReason.INVALID_REQUIRED_ANSWER
    if "ambiguous submit" in combined:
        return FailureReason.AMBIGUOUS_SUBMIT
    if any(term in combined for term in ["profile", "missing", "required", "unknown"]):
        return FailureReason.MISSING_PROFILE_FIELD
    
    # Stuck
    if "stuck" in combined or "max steps" in combined or "max passes" in combined:
        return FailureReason.STUCK_OPERATION
    
    return FailureReason.UNCLASSIFIED


def _classify_reason(reason: FailureReason) -> FailureClass:
    """Map reason to failure class."""
    if reason in TRANSIENT_REASONS:
        return FailureClass.TRANSIENT
    if reason in PERMANENT_REASONS:
        return FailureClass.PERMANENT
    if reason in SECURITY_BLOCKED_REASONS:
        return FailureClass.SECURITY_BLOCKED
    if reason in DATA_RELATED_REASONS:
        return FailureClass.DATA_RELATED
    if reason in INFRASTRUCTURE_REASONS:
        return FailureClass.INFRASTRUCTURE
    if reason in SESSION_REASONS:
        return FailureClass.INFRASTRUCTURE  # Treat session as infrastructure
    if reason in SUBMISSION_UNCERTAIN_REASONS:
        return FailureClass.PERMANENT  # Don't retry uncertain submissions
    if reason in STUCK_REASONS:
        return FailureClass.PERMANENT
    return FailureClass.UNKNOWN


def _get_max_retries(failure_class: FailureClass) -> int:
    """Get max retries for failure class."""
    if failure_class == FailureClass.TRANSIENT:
        return 3
    if failure_class == FailureClass.INFRASTRUCTURE:
        return 2
    return 0


def _get_initial_backoff(failure_class: FailureClass) -> int:
    """Get initial backoff in ms for failure class."""
    if failure_class == FailureClass.TRANSIENT:
        return 1000
    if failure_class == FailureClass.INFRASTRUCTURE:
        return 2000
    return 0


class RetryPolicy:
    """Bounded retry policy with exponential backoff."""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_backoff_ms: int = 1000,
        max_backoff_ms: int = 10000,
        backoff_multiplier: float = 2.0,
        jitter: bool = True,
    ):
        self.max_attempts = max(1, max_attempts)
        self.base_backoff_ms = base_backoff_ms
        self.max_backoff_ms = max_backoff_ms
        self.backoff_multiplier = backoff_multiplier
        self.jitter = jitter
    
    def calculate_backoff(self, attempt: int) -> int:
        """Calculate backoff for attempt number (0-indexed)."""
        backoff = min(
            self.base_backoff_ms * (self.backoff_multiplier ** attempt),
            self.max_backoff_ms,
        )
        if self.jitter:
            import random
            backoff = int(backoff * (0.5 + random.random()))
        return backoff
    
    def should_retry(self, attempt: int, failure: FailureInfo) -> bool:
        """Check if should retry based on attempt and failure info."""
        if attempt >= self.max_attempts:
            return False
        if not failure.recoverable:
            return False
        if failure.terminal:
            return False
        return True


class CircuitBreaker:
    """Circuit breaker for preventing cascading failures."""
    
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout_ms: int = 60000,
        half_open_max_calls: int = 3,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout_ms = recovery_timeout_ms
        self.half_open_max_calls = half_open_max_calls
        
        self._failure_count = 0
        self._last_failure_time: float = 0
        self._state = "closed"  # closed, open, half_open
        self._half_open_calls = 0
        self._lock = __import__('threading').RLock()
    
    @property
    def state(self) -> str:
        with self._lock:
            if self._state == "open":
                if time.time() - self._last_failure_time >= self.recovery_timeout_ms / 1000:
                    self._state = "half_open"
                    self._half_open_calls = 0
            return self._state
    
    def record_success(self) -> None:
        with self._lock:
            self._failure_count = 0
            if self._state == "half_open":
                self._state = "closed"
    
    def record_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            
            if self._state == "half_open":
                self._state = "open"
            elif self._state == "closed" and self._failure_count >= self.failure_threshold:
                self._state = "open"
    
    def can_execute(self) -> bool:
        with self._lock:
            if self.state == "closed":
                return True
            if self.state == "half_open":
                if self._half_open_calls < self.half_open_max_calls:
                    self._half_open_calls += 1
                    return True
                return False
            return False
    
    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "name": self.name,
                "state": self.state,
                "failure_count": self._failure_count,
                "failure_threshold": self.failure_threshold,
                "last_failure_time": self._last_failure_time,
            }

    def reset(self) -> None:
        """Reset circuit breaker to closed state."""
        with self._lock:
            self._failure_count = 0
            self._last_failure_time = 0
            self._state = "closed"
            self._half_open_calls = 0


# Global circuit breakers
_browser_circuit_breaker: Optional[CircuitBreaker] = None
_llm_circuit_breaker: Optional[CircuitBreaker] = None
_knowledge_circuit_breaker: Optional[CircuitBreaker] = None


def get_browser_circuit_breaker() -> CircuitBreaker:
    global _browser_circuit_breaker
    if _browser_circuit_breaker is None:
        _browser_circuit_breaker = CircuitBreaker(
            name="browser",
            failure_threshold=5,
            recovery_timeout_ms=60000,
        )
    return _browser_circuit_breaker


def get_llm_circuit_breaker() -> CircuitBreaker:
    global _llm_circuit_breaker
    if _llm_circuit_breaker is None:
        _llm_circuit_breaker = CircuitBreaker(
            name="llm",
            failure_threshold=3,
            recovery_timeout_ms=120000,
        )
    return _llm_circuit_breaker


def get_knowledge_circuit_breaker() -> CircuitBreaker:
    global _knowledge_circuit_breaker
    if _knowledge_circuit_breaker is None:
        _knowledge_circuit_breaker = CircuitBreaker(
            name="knowledge",
            failure_threshold=5,
            recovery_timeout_ms=30000,
        )
    return _knowledge_circuit_breaker


def execute_with_retry(
    operation: Callable[[], Any],
    failure_info: FailureInfo,
    retry_policy: Optional[RetryPolicy] = None,
    on_retry: Optional[Callable[[int, FailureInfo], None]] = None,
) -> tuple[Any, FailureInfo]:
    """Execute operation with retry policy."""
    logger = get_logger(__name__)
    retry_policy = retry_policy or RetryPolicy(
        max_attempts=failure_info.max_retries,
        base_backoff_ms=failure_info.backoff_ms,
    )
    
    attempt = 0
    last_exception = failure_info.exception
    
    while True:
        try:
            result = operation()
            if attempt > 0:
                logger.info(f"Operation succeeded on retry attempt {attempt}")
            return result, failure_info
        
        except Exception as exc:
            last_exception = exc
            failure_info.retry_count = attempt + 1
            failure_info.exception = exc
            
            if not retry_policy.should_retry(attempt, failure_info):
                failure_info.terminal = True
                logger.warning(
                    f"Operation failed after {attempt + 1} attempts, "
                    f"class={failure_info.failure_class.value}, "
                    f"reason={failure_info.reason.value}: {exc}"
                )
                raise
            
            backoff = retry_policy.calculate_backoff(attempt)
            logger.warning(
                f"Operation failed (attempt {attempt + 1}/{retry_policy.max_attempts}), "
                f"retrying in {backoff}ms: {failure_info.reason.value}: {exc}"
            )
            
            if on_retry:
                on_retry(attempt, failure_info)
            
            time.sleep(backoff / 1000)
            attempt += 1
    
    # Should not reach here
    raise last_exception


def is_browser_failure(exc: Exception) -> bool:
    """Check if exception indicates browser failure."""
    exc_type = type(exc).__name__
    exc_msg = str(exc).lower()
    combined = f"{exc_type} {exc_msg}"
    
    browser_indicators = [
        "target closed",
        "context closed",
        "browser closed",
        "page closed",
        "browser process",
        "process exited",
        "connection closed",
        "browser disconnected",
        "session closed",
        "crash",
    ]
    
    return any(indicator in combined for indicator in browser_indicators)


def is_session_failure(exc: Exception) -> bool:
    """Check if exception indicates session/auth failure."""
    exc_msg = str(exc).lower()
    
    session_indicators = [
        "session expired",
        "authentication required",
        "unauthorized",
        "login required",
        "please log in",
        "session invalid",
        "token expired",
        "401",
        "403",
    ]
    
    return any(indicator in exc_msg for indicator in session_indicators)


def is_submission_uncertain(exc: Exception, page_url: str = "") -> bool:
    """Check if failure indicates submission uncertainty."""
    exc_msg = str(exc).lower()
    url_lower = page_url.lower()
    
    # Submit was clicked but no confirmation received
    if "submit" in exc_msg and any(term in exc_msg for term in [
        "timeout", "confirmation", "verify", "uncertain", "no response"
    ]):
        return True
    
    # On review/submitted page but detection failed
    if any(term in url_lower for term in ["review", "submitted", "confirmation"]):
        if "timeout" in exc_msg or "detection" in exc_msg:
            return True
    
    return False