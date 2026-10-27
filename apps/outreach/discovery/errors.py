"""Error classification and the retry policy of the discovery worker.

Every failure is classified into exactly one category so that the
worker can decide, without guessing, whether a failure is worth
retrying:

===========================  ==========  ================================
category                     retryable   typical cause
===========================  ==========  ================================
``network_timeout``          yes         the connection timed out
``temporary_server_error``   yes         5xx / connection reset
``rate_limit``               yes         429 / slow down
``selector_error``           bounded     the page layout changed
``authentication_expired``   no          the session is gone
``verification_required``    no          a challenge needs a human
``search_quota_limit``       no          the account hit its search cap
``invalid_query``            no          the query itself is unusable
``access_restricted``        no          the source refused this client
``database_error``           yes         SQLite lock / transient write error
``unexpected_error``         bounded     an unhandled exception
===========================  ==========  ================================

A permanent failure never retries: repeating a request that was refused
only wastes quota and hammers the source.
"""

from __future__ import annotations

import random
import socket
import sqlite3
import time
from dataclasses import dataclass

from django.db import OperationalError, ProgrammingError


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

NETWORK_TIMEOUT = "network_timeout"
TEMPORARY_SERVER_ERROR = "temporary_server_error"
SELECTOR_ERROR = "selector_error"
AUTHENTICATION_EXPIRED = "authentication_expired"
VERIFICATION_REQUIRED = "verification_required"
SEARCH_QUOTA_LIMIT = "search_quota_limit"
RATE_LIMIT = "rate_limit"
INVALID_QUERY = "invalid_query"
ACCESS_RESTRICTED = "access_restricted"
DATABASE_ERROR = "database_error"
UNEXPECTED_ERROR = "unexpected_error"

ERROR_CATEGORIES: tuple[str, ...] = (
    NETWORK_TIMEOUT,
    TEMPORARY_SERVER_ERROR,
    SELECTOR_ERROR,
    AUTHENTICATION_EXPIRED,
    VERIFICATION_REQUIRED,
    SEARCH_QUOTA_LIMIT,
    RATE_LIMIT,
    INVALID_QUERY,
    ACCESS_RESTRICTED,
    DATABASE_ERROR,
    UNEXPECTED_ERROR,
)

#: Categories that may be retried without any further condition.
RETRYABLE_CATEGORIES: frozenset[str] = frozenset(
    {NETWORK_TIMEOUT, TEMPORARY_SERVER_ERROR, RATE_LIMIT, DATABASE_ERROR}
)

#: Categories that may be retried a limited number of times (the retry
#: then also triggers a diagnostic snapshot instead of another request).
BOUNDED_CATEGORIES: frozenset[str] = frozenset({SELECTOR_ERROR, UNEXPECTED_ERROR})


@dataclass
class ClassifiedError:
    """A failure with its category and its retry decision."""

    category: str
    message: str
    retryable: bool = False
    source: str = ""
    details: dict | None = None

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "message": self.message,
            "retryable": self.retryable,
            "source": self.source,
            "details": dict(self.details or {}),
        }


class DiscoveryError(Exception):
    """Base class of the discovery worker's own errors."""

    category = UNEXPECTED_ERROR


class SelectorError(DiscoveryError):
    """The page layout did not contain what the parser expects."""

    category = SELECTOR_ERROR


class VerificationRequiredError(DiscoveryError):
    """A challenge / verification must be resolved by a human."""

    category = VERIFICATION_REQUIRED


class SearchQuotaError(DiscoveryError):
    """The account reached the platform's search limit."""

    category = SEARCH_QUOTA_LIMIT


class AuthenticationExpiredError(DiscoveryError):
    """The stored session is no longer authenticated."""

    category = AUTHENTICATION_EXPIRED


class AccessRestrictedError(DiscoveryError):
    """The source refused automated access."""

    category = ACCESS_RESTRICTED

    def __init__(self, message: str, *, host: str = "", status: int = 0):
        super().__init__(message)
        self.host = host
        self.status = status


def classify_error(exc: BaseException, *, source: str = "") -> ClassifiedError:
    """Classify an exception into one of :data:`ERROR_CATEGORIES`."""
    message = str(exc) or exc.__class__.__name__

    if isinstance(exc, DiscoveryError):
        category = exc.category
    elif isinstance(exc, (socket.timeout, TimeoutError)):
        category = NETWORK_TIMEOUT
    elif isinstance(exc, sqlite3.OperationalError):
        category = DATABASE_ERROR
    elif isinstance(exc, (OperationalError, ProgrammingError)):
        category = DATABASE_ERROR
    elif isinstance(exc, ConnectionError):
        category = TEMPORARY_SERVER_ERROR
    else:
        name = exc.__class__.__name__.lower()
        text = message.lower()
        if "timeout" in name or "timed out" in text:
            category = NETWORK_TIMEOUT
        elif "429" in text or "rate limit" in text or "too many requests" in text:
            category = RATE_LIMIT
        elif "quota" in text or "monthly limit" in text or "search limit" in text:
            category = SEARCH_QUOTA_LIMIT
        elif "verification" in text or "challenge" in text or "captcha" in text:
            category = VERIFICATION_REQUIRED
        elif "login" in text or "unauthenticated" in text or "session" in text:
            category = AUTHENTICATION_EXPIRED
        elif "selector" in text or "no such element" in text:
            category = SELECTOR_ERROR
        elif "403" in text or "401" in text or "blocked" in text or "forbidden" in text:
            category = ACCESS_RESTRICTED
        elif "500" in text or "502" in text or "503" in text or "reset by peer" in text:
            category = TEMPORARY_SERVER_ERROR
        else:
            category = UNEXPECTED_ERROR

    retryable = category in RETRYABLE_CATEGORIES
    details: dict = {}
    host = getattr(exc, "host", "")
    status = getattr(exc, "status", 0)
    if host:
        details["host"] = host
    if status:
        details["status"] = status
    return ClassifiedError(
        category=category,
        message=message,
        retryable=retryable,
        source=source,
        details=details,
    )


# ---------------------------------------------------------------------------
# Retry policy
# ---------------------------------------------------------------------------


@dataclass
class BackoffPolicy:
    """Bounded exponential backoff with jitter."""

    max_attempts: int = 3
    base_seconds: float = 2.0
    multiplier: float = 2.0
    max_seconds: float = 60.0
    jitter: float = 0.25

    def delay_for(self, attempt: int, *, rng: random.Random | None = None) -> float:
        """The delay before ``attempt`` + 1 (attempt is 1-based)."""
        delay = self.base_seconds * (self.multiplier ** max(0, attempt - 1))
        delay = min(delay, self.max_seconds)
        if self.jitter:
            source = rng or random
            delay += delay * self.jitter * source.random()
        return round(delay, 3)


def should_retry(error: ClassifiedError, attempt: int, *, max_attempts: int) -> bool:
    """Whether another attempt is allowed for this failure."""
    if attempt >= max_attempts:
        return False
    if error.retryable:
        return True
    return error.category in BOUNDED_CATEGORIES


def sleep_seconds(seconds: float) -> None:
    """Indirection so tests never really sleep."""
    if seconds > 0:
        time.sleep(seconds)
