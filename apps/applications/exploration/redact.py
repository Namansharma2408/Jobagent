"""Log privacy: redact secrets before anything is written to artifacts."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_SENSITIVE_KEYS = {
    "cookie", "cookies", "authorization", "proxy-authorization",
    "x-api-key", "api_key", "apikey", "token", "access_token",
    "refresh_token", "id_token", "session", "sessionid", "session_id",
    "jsessionid", "csrf", "csrf_token", "xsrf", "password", "passwd",
    "secret", "client_secret", "set-cookie",
}

_SENSITIVE_QUERY_KEYS = {
    "token", "access_token", "auth", "session", "sessionid", "sid",
    "api_key", "key", "code", "password", "secret",
    # PII-bearing keys: ATS forms fire live validator fetches with the
    # applicant's filled values in the query string (observed:
    # Greenhouse email-address-validator?address=<email>).
    "address", "email", "e-mail", "phone", "phone_number", "mobile",
    "name", "first_name", "last_name", "full_name",
}

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"\+?\d[\d\s\-()]{7,}\d")
_TOKEN_PARAM_RE = re.compile(
    r"((?:validity)?[Tt]oken|session[A-Za-z]*|auth[A-Za-z]*)=[^&\"'<> ]+")


def scrub_pii(text: str, *, limit: int | None = None) -> str:
    """Mask filled applicant PII + opaque tokens in saved DOM/HTML blobs."""
    if not text:
        return text
    cleaned = _EMAIL_RE.sub("[EMAIL-REDACTED]", text)
    cleaned = _PHONE_RE.sub("[PHONE-REDACTED]", cleaned)
    cleaned = _TOKEN_PARAM_RE.sub(r"\1=[TOKEN-REDACTED]", cleaned)
    if limit is not None:
        cleaned = cleaned[:limit]
    return cleaned

_VALUE_RE = re.compile(r"(?i)(bearer\s+[A-Za-z0-9._\-~+/=]+)")


def redact_value(value: str) -> str:
    if not value:
        return value
    return _VALUE_RE.sub("Bearer [REDACTED]", value)


def redact_headers(headers: dict) -> dict:
    clean: dict[str, str] = {}
    for key, value in (headers or {}).items():
        if str(key).lower() in _SENSITIVE_KEYS:
            clean[str(key)] = "[REDACTED]"
        else:
            clean[str(key)] = redact_value(str(value))[:500]
    return clean


def redact_url(url: str) -> str:
    try:
        parts = urlsplit(url or "")
        if not parts.query:
            return url or ""
        kept = []
        for k, v in parse_qsl(parts.query, keep_blank_values=True):
            if k.lower() in _SENSITIVE_QUERY_KEYS:
                kept.append((k, "[REDACTED]"))
            elif len(v) > 160:
                # Long opaque tokens (embed validityTokens, session-ish
                # strings) are never needed for analysis.
                kept.append((k, "[LONG-REDACTED]"))
            else:
                kept.append((k, v[:300]))
        return urlunsplit((parts.scheme, parts.netloc, parts.path,
                           urlencode(kept), parts.fragment))
    except Exception:
        return "[UNPARSEABLE-URL]"


def sanitize_text(text: str, *, limit: int = 2000) -> str:
    return redact_value(text or "")[:limit]
