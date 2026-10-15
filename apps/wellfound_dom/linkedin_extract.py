"""LinkedIn contact extraction + dedup for the Wellfound DOM bulk run."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

_LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/[^\s\"'<>]+", re.I)

#: Only personal-profile URLs (/in/<slug>) are valid outreach contacts.
_PROFILE_PATH_RE = re.compile(r"^/in/([A-Za-z0-9\-_%]+)/?$")
_NON_PROFILE_REASONS = (
    ("/company/", "company_page_not_profile"),
    ("/jobs/", "job_page_not_profile"),
    ("/posts/", "post_not_profile"),
    ("/school/", "school_page_not_profile"),
    ("/showcase/", "showcase_page_not_profile"),
    ("/groups/", "group_not_profile"),
)


@dataclass
class ContactCandidate:
    """A discovered LinkedIn contact (discovery only; never messaged)."""

    linkedin_url: str
    name: str = ""
    company: str = ""
    source_job_id: str = ""
    role: str = ""
    source_page: str = ""
    contact_type: str = "linkedin_profile"


def classify_linkedin_url(url: str) -> tuple[str, str]:
    """Classify a LinkedIn URL.

    Returns ``(canonical_url, reason)``. Canonical URLs always use the
    ``https://www.linkedin.com/in/<slug>`` form with query/fragment
    stripped. Invalid or non-profile URLs return ``("", reason)``.
    """
    raw = (url or "").strip().rstrip(".,;)")
    if not raw:
        return "", "empty"
    try:
        parts = urlsplit(raw)
    except Exception:
        return "", "unparseable"
    netloc = parts.netloc.lower()
    if "linkedin.com" not in netloc:
        return "", "not_linkedin"
    path = parts.path.rstrip("/") or "/"
    lowered = path.lower()
    if not parts.path.startswith("/in/") and not lowered.startswith("/in/"):
        for prefix, reason in _NON_PROFILE_REASONS:
            if lowered.startswith(prefix):
                return "", reason
        return "", "not_profile_url"
    match = _PROFILE_PATH_RE.match(path)
    if not match:
        return "", "malformed_profile_slug"
    slug = match.group(1)
    if len(slug) < 2 or len(slug) > 100:
        return "", "implausible_profile_slug"
    return f"https://www.linkedin.com/in/{slug.lower()}", ""


def canonical_linkedin_url(url: str) -> str:
    """Canonical ``https://www.linkedin.com/in/<slug>`` URL, or "".

    Never infers a profile URL from a name; only explicit URLs are accepted.
    """
    canonical, _reason = classify_linkedin_url(url)
    return canonical


def extract_linkedin_contacts(
    html: str = "",
    *,
    company: str = "",
    source_job_id: str = "",
    listings: list | None = None,
) -> list[ContactCandidate]:
    """Extract unique LinkedIn contacts from HTML and/or parsed listings.

    Dedupes by canonical URL so a contact shared across listings is
    returned once (first-seen source wins).
    """
    seen: dict[str, ContactCandidate] = {}

    def _add(raw: str, comp: str, job: str, name: str = "") -> None:
        canon = canonical_linkedin_url(raw)
        if not canon or canon in seen:
            return
        seen[canon] = ContactCandidate(
            linkedin_url=canon, name=name, company=comp, source_job_id=job
        )

    if html:
        for raw in _LINKEDIN_RE.findall(html):
            _add(raw, company, source_job_id)
    for item in listings or []:
        if isinstance(item, dict):
            comp = str(item.get("company", "") or company)
            job = str(item.get("job_id", "") or source_job_id)
            blobs = [
                str(item.get("description", "")),
                str(item.get("description_snippet", "")),
            ]
            urls = list(item.get("linkedin_urls", []) or [])
            for blob in blobs:
                urls.extend(_LINKEDIN_RE.findall(blob))
            for raw in urls:
                _add(raw, comp, job)
        else:
            blob = getattr(item, "description_snippet", "") or ""
            for raw in _LINKEDIN_RE.findall(str(blob)):
                _add(raw, company, source_job_id)
            for raw in getattr(item, "linkedin_urls", []) or []:
                _add(raw, company, source_job_id)
    return list(seen.values())
