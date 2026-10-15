"""Deterministic job identity and URL canonicalization."""

from __future__ import annotations

import hashlib
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "fbclid",
    "gclid",
}


def canonicalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    query = urlencode(
        sorted(
            (key, value)
            for key, value in parse_qsl(parsed.query, keep_blank_values=True)
            if key.lower() not in TRACKING_PARAMS
        )
    )
    path = parsed.path or "/"
    if len(path) > 1:
        path = path.rstrip("/")
    return urlunparse(
        (
            parsed.scheme.lower(),
            (parsed.hostname or "").lower() + (
                f":{parsed.port}" if parsed.port and parsed.port not in (80, 443) else ""
            ),
            path,
            "",
            query,
            "",
        )
    )


def job_identity(
    provider: str,
    external_job_id: str | None,
    canonical_url: str,
) -> str:
    key = f"{provider}:{external_job_id or canonical_url}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


def content_hash(text: str | None) -> str:
    return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()


def job_content_hash(normalized) -> str:
    """Deterministic hash over mutable discovery fields (Phase 22).

    Covers title, description, location, remote, employment type,
    compensation, application URL, workplace type, and department —
    everything discovery is allowed to refresh. Excludes volatile
    timestamps and scores so unchanged postings produce no writes.
    """
    parts = [
        (normalized.title or "").strip(),
        (normalized.description or "").strip(),
        (normalized.location or "").strip(),
        str(normalized.remote),
        (normalized.employment_type or "").strip(),
        str(normalized.salary_min),
        str(normalized.salary_max),
        (normalized.currency or "").strip(),
        (normalized.application_url or "").strip(),
        (getattr(normalized, "workplace_type", None) or "").strip(),
        (normalized.department or "").strip(),
    ]
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()
