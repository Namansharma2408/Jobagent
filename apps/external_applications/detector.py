"""Centralized external application provider detection.

All provider-specific URL checks live here so the rest of the
codebase never hardcodes hostnames.
"""

from __future__ import annotations

from urllib.parse import urlparse

GOOGLE_FORMS = "google_forms"
UNKNOWN = "unknown"
NONE = "none"

_GOOGLE_FORMS_HOSTS = (
    "docs.google.com",
    "forms.google.com",
)


def detect_application_provider(url: str | None) -> str:
    """Classify an external application URL by provider.

    Returns GOOGLE_FORMS, UNKNOWN (a real external URL we do not
    have a worker for), or NONE (empty/invalid input).
    """
    if not url:
        return NONE

    try:
        parsed = urlparse(url.strip())
    except (ValueError, AttributeError):
        return NONE

    if not parsed.scheme or not parsed.netloc:
        return NONE

    host = parsed.netloc.lower()
    path = parsed.path.lower()

    for known_host in _GOOGLE_FORMS_HOSTS:
        if host == known_host or host.endswith("." + known_host):
            if known_host == "docs.google.com":
                if path.startswith("/forms/"):
                    return GOOGLE_FORMS
            else:
                return GOOGLE_FORMS

    return UNKNOWN


def is_external_application_url(url: str | None) -> bool:
    """True when the URL looks like a real external application page."""
    return detect_application_provider(url) in (GOOGLE_FORMS, UNKNOWN)
