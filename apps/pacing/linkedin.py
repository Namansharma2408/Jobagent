"""LinkedIn safety handling.

Detects restriction/verification/captcha/challenge signals and
forces an immediate, non-retryable human handoff. No bypass logic:
detection only ever stops automation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class LinkedInEvent(str, Enum):
    CAPTCHA = "captcha"
    IDENTITY_VERIFICATION = "identity_verification"
    LOGIN_CHALLENGE = "login_challenge"
    RESTRICTION = "account_restriction"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    EASY_APPLY_PAUSE = "easy_apply_pause"
    RATE_LIMIT = "rate_limit"
    HTTP_429 = "http_429"
    AUTHENTICATION_CHALLENGE = "authentication_challenge"
    NONE = "none"


_CAPTCHA_TERMS = (
    "captcha",
    "recaptcha",
    "hcaptcha",
    "challenge: please verify",
)
_IDENTITY_TERMS = (
    "identity verification",
    "verify your identity",
    "security verification",
    "confirm your identity",
)
_LOGIN_TERMS = (
    "sign in to continue",
    "please log in",
    "login challenge",
    "checkpoint",
)
_RESTRICTION_TERMS = (
    "account restricted",
    "account has been restricted",
    "temporarily restricted",
    "your account has been suspended",
    "account is suspended",
)
_SUSPICIOUS_TERMS = (
    "unusual activity",
    "suspicious activity",
    "we noticed unusual",
    "unusual sign-in",
)
_PAUSE_TERMS = (
    "easy apply is currently",
    "easy apply paused",
    "you've reached the easy apply limit",
    "easy apply limit",
    "easy apply application limit",
    "reached the daily limit",
    "reached today's limit",
    "application limit for today",
    "limit for today",
    "applications are paused",
)
_RATE_LIMIT_TERMS = (
    "too many requests",
    "rate limit",
    "you are being rate limited",
    "please slow down",
)

_URL_SIGNALS = (
    ("/checkpoint/", LinkedInEvent.LOGIN_CHALLENGE),
    ("/challenge/", LinkedInEvent.AUTHENTICATION_CHALLENGE),
    ("/authwall", LinkedInEvent.AUTHENTICATION_CHALLENGE),
)


@dataclass(frozen=True)
class LinkedInSignal:
    event: LinkedInEvent
    matched_text: str = ""


class LinkedInProtectionError(RuntimeError):
    """Raised when a LinkedIn protection signal is observed.

    Automation must stop, state must be persisted, and the user
    must be notified. It is never retryable automatically.
    """

    def __init__(self, signal: LinkedInSignal) -> None:
        self.signal = signal
        super().__init__(
            f"LinkedIn protection signal: {signal.event.value} "
            f"({signal.matched_text!r}). Automation stopped."
        )


def classify_linkedin_text(text: str) -> LinkedInSignal:
    lowered = (text or "").lower()
    for terms, event in (
        (_RESTRICTION_TERMS, LinkedInEvent.RESTRICTION),
        (_SUSPICIOUS_TERMS, LinkedInEvent.SUSPICIOUS_ACTIVITY),
        (_CAPTCHA_TERMS, LinkedInEvent.CAPTCHA),
        (_IDENTITY_TERMS, LinkedInEvent.IDENTITY_VERIFICATION),
        (_PAUSE_TERMS, LinkedInEvent.EASY_APPLY_PAUSE),
        (_RATE_LIMIT_TERMS, LinkedInEvent.RATE_LIMIT),
        (_LOGIN_TERMS, LinkedInEvent.LOGIN_CHALLENGE),
    ):
        for term in terms:
            if term in lowered:
                return LinkedInSignal(event=event, matched_text=term)
    return LinkedInSignal(event=LinkedInEvent.NONE)


def classify_linkedin_url(url: str) -> LinkedInSignal:
    lowered = (url or "").lower()
    for fragment, event in _URL_SIGNALS:
        if fragment in lowered:
            return LinkedInSignal(event=event, matched_text=fragment)
    return LinkedInSignal(event=LinkedInEvent.NONE)


def check_linkedin_page(
    *,
    url: str = "",
    text: str = "",
    status_code: int | None = None,
) -> LinkedInSignal:
    if status_code == 429:
        return LinkedInSignal(event=LinkedInEvent.HTTP_429, matched_text="429")
    signal = classify_linkedin_url(url)
    if signal.event is not LinkedInEvent.NONE:
        return signal
    return classify_linkedin_text(text)


def assert_linkedin_allowed(
    *, url: str = "", text: str = "", status_code: int | None = None
) -> None:
    """Raise LinkedInProtectionError when a protection signal appears."""
    signal = check_linkedin_page(url=url, text=text, status_code=status_code)
    if signal.event is not LinkedInEvent.NONE:
        raise LinkedInProtectionError(signal)


_SENSITIVE_PATTERNS = (
    re.compile(r"li_at=[^;]+"),
    re.compile(r"JSESSIONID=[^;]+"),
    re.compile(r"cookie[^\"']*", re.IGNORECASE),
    re.compile(r"password\s*[=:]\s*\S+", re.IGNORECASE),
)


def redact_secrets(text: str) -> str:
    """Strip cookies/tokens/passwords from a log line."""
    for pattern in _SENSITIVE_PATTERNS:
        text = pattern.sub("[redacted]", text or "")
    return text
