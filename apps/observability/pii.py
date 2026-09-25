"""PII masking for logs — Phase 0 item 4.

Rules:
- phone: keep country prefix + last 2 digits, mask middle: +91********13
- email: keep first 2 chars of local part + domain: na***@e***.com
- tokens / passwords / cookies / secrets / api keys: fully redacted.
- generic values: truncate to avoid dumping JD blobs.
"""
from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"^([^@\s]{1,64})@([^@\s]{1,253})$")
_DIGITS_RE = re.compile(r"\d")
_TOKEN_KEYS = {
    "token", "session_token", "auth_token", "password", "passwd",
    "cookie", "cookies", "credential", "credentials", "secret",
    "api_key", "apikey", "sessionid", "authorization",
}


def mask_phone(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    digits = "".join(ch for ch in text if ch.isdigit())
    if len(digits) < 4:
        return "***"
    # Preserve leading + and non-digit prefix (e.g. +91, +1)
    prefix = ""
    stripped = text.strip()
    if stripped.startswith("+"):
        # keep + and first 1-3 digits as country code hint without leaking full number
        prefix = "+" + (digits[:2] if len(digits) > 6 else digits[:1])
        return f"{prefix}********{digits[-2:]}"
    return f"********{digits[-2:]}"


def mask_email(value: object) -> str:
    text = str(value or "").strip()
    m = _EMAIL_RE.match(text)
    if not m:
        # Not an email — fall back to generic truncation
        return truncate_for_log(text, 64)
    local, domain = m.group(1), m.group(2)
    if "." in domain:
        parts = domain.split(".")
        masked_domain = parts[0][:1] + "***." + ".".join(parts[1:])
    else:
        masked_domain = domain[:1] + "***"
    return f"{local[:2]}***@{masked_domain}"


def is_sensitive_key(key: object) -> bool:
    return str(key or "").strip().lower() in _TOKEN_KEYS


def mask_value(value: object, *, field_hint: str = "") -> str:
    """Mask a value for logging given an optional field hint."""
    hint = str(field_hint or "").lower()
    text = str(value or "")
    if not text:
        return ""
    if is_sensitive_key(hint) or is_sensitive_key(text[:64]):
        return "[REDACTED]"
    if "phone" in hint or "mobile" in hint or "tel" in hint or "isd" in hint:
        return mask_phone(text)
    if "email" in hint or "@" in text:
        # Only treat as email if it looks like one
        if "@" in text and "." in text:
            # Could be "Email address" answer — mask it
            maybe = text.strip().split()[0]
            if _EMAIL_RE.match(maybe):
                return mask_email(maybe)
        if "email" in hint:
            return mask_email(text)
    return truncate_for_log(text, 120)


def truncate_for_log(value: object, max_len: int = 120) -> str:
    text = str(value or "")
    if len(text) <= max_len:
        return text
    return text[:max_len] + f"...[truncated {len(text) - max_len} chars]"


def sanitize_for_log(message: str) -> str:
    """Best-effort redaction of emails/phones/tokens inside free text."""
    if not message:
        return message
    # Emails
    message = re.sub(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        lambda m: mask_email(m.group(0)),
        message,
    )
    # Long digit runs (phones) — keep last 2
    message = re.sub(
        r"\+?\d[\d\s\-()]{7,}\d",
        lambda m: mask_phone(m.group(0)),
        message,
    )
    # token=... / password=... patterns
    message = re.sub(
        r"(?i)(token|password|secret|api[_-]?key|cookie|session)[\"']?\s*[:=]\s*[\"']?[^\"'\s,}]+",
        r"\1=[REDACTED]",
        message,
    )
    return message
