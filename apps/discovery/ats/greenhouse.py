"""Greenhouse provider.

Official interface (verified against the current Greenhouse Job Board API
docs at https://developers.greenhouse.io/job-board.html):

    GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true

- Public: no authentication for GET endpoints.
- No pagination: a single response carries ``jobs`` + ``meta.total``.
- List fields: id, title, absolute_url, location{name}, updated_at,
  content (with ?content=true), departments[{name}],
  offices[{name, location}], metadata, requisition_id.
- Detail endpoint (not used for bulk discovery, supported for
  normalization): GET .../jobs/{id}?pay_transparency=true exposes
  ``pay_input_ranges`` [{min_cents, max_cents, currency_type}].

Public job URL: ``absolute_url`` when present, else
``https://boards.greenhouse.io/{board}/jobs/{id}``.
"""

from __future__ import annotations

import html
import logging
import re
from typing import Any

from apps.discovery.ats.base import ATSProvider, register_ats_provider
from apps.discovery.ats.http import get_json
from apps.discovery.ats.types import ATSConfigurationError
from apps.discovery.identity import canonicalize_url
from apps.discovery.providers.base import NormalizedJob

logger = logging.getLogger(__name__)

BOARDS_API = "https://boards-api.greenhouse.io/v1/boards"
PARSER_VERSION = "ats_greenhouse_v1"


def _strip_html(text: str | None) -> str:
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", cleaned).strip()


def _location_names(posting: dict[str, Any]) -> str:
    parts: list[str] = []
    loc = posting.get("location") or {}
    if isinstance(loc, dict) and loc.get("name"):
        parts.append(str(loc["name"]))
    for office in posting.get("offices") or []:
        if not isinstance(office, dict):
            continue
        name = office.get("name")
        office_loc = office.get("location")
        if name and name not in parts:
            parts.append(str(name))
        if office_loc and office_loc not in parts:
            parts.append(str(office_loc))
    # Deduplicate case-insensitively, preserve order.
    seen: set[str] = set()
    unique: list[str] = []
    for part in parts:
        key = part.strip().lower()
        if part.strip() and key not in seen:
            seen.add(key)
            unique.append(part.strip())
    return ", ".join(unique)


def _is_remote(location: str) -> bool | None:
    if not location:
        return None
    lowered = location.lower()
    if "remote" in lowered:
        return True
    return False


def _pay_from_ranges(ranges: Any) -> tuple[float | None, float | None, str | None]:
    """Parse Greenhouse pay_input_ranges (cents) if present."""
    if not isinstance(ranges, list) or not ranges:
        return None, None, None
    for entry in ranges:
        if not isinstance(entry, dict):
            continue
        try:
            lo = entry.get("min_cents")
            hi = entry.get("max_cents")
            cur = entry.get("currency_type")
            lo_f = float(lo) / 100.0 if lo is not None else None
            hi_f = float(hi) / 100.0 if hi is not None else None
            if lo_f is None and hi_f is None:
                continue
            return lo_f, hi_f, str(cur) if cur else None
        except (TypeError, ValueError):
            continue
    return None, None, None


@register_ats_provider("greenhouse")
class GreenhouseProvider(ATSProvider):
    name = "greenhouse"
    # Bulk board listing: location + department data present on postings,
    # apply URL always available. No salary / dates / employment type on
    # the list endpoint, no server-side search.
    capabilities = frozenset(
        {"location_filter", "department_filter", "application_url"}
    )

    # -- discovery ---------------------------------------------------

    def discover_jobs(
        self, company: str, identifier: str
    ) -> list[NormalizedJob]:
        token = (identifier or "").strip()
        if not token:
            raise ATSConfigurationError(
                self.name, "empty Greenhouse board token"
            )
        url = f"{BOARDS_API}/{token}/jobs"

        def _fetch() -> Any:
            return get_json(
                self._session,
                url,
                provider=self.name,
                timeout_s=self._timeout_s,
                params={"content": "true"},
            )

        payload = self.fetch_with_retry(_fetch)
        if not isinstance(payload, dict) or not isinstance(
            payload.get("jobs"), list
        ):
            raise ATSConfigurationError(
                self.name,
                f"unexpected Greenhouse response shape for board {token!r}",
            )
        jobs: list[NormalizedJob] = []
        for posting in payload["jobs"]:
            try:
                normalized = self.normalize_posting(
                    posting, company=company, identifier=token
                )
            except Exception as exc:
                logger.warning(
                    "[ats:greenhouse] skipping malformed posting "
                    "for board %r: %s: %s",
                    token,
                    type(exc).__name__,
                    exc,
                )
                continue
            if normalized is not None:
                jobs.append(normalized)
        logger.info(
            "[ats:greenhouse] board=%r company=%r jobs=%d",
            token,
            company,
            len(jobs),
        )
        return jobs

    # -- normalization -----------------------------------------------

    def normalize_posting(
        self, posting: dict, *, company: str, identifier: str
    ) -> NormalizedJob | None:
        if not isinstance(posting, dict):
            return None
        raw_id = posting.get("id")
        if raw_id is None or (isinstance(raw_id, str) and not raw_id.strip()):
            logger.debug("[ats:greenhouse] skipping posting without id")
            return None
        provider_job_id = str(raw_id).strip()
        title = str(posting.get("title") or "").strip()
        if not title:
            logger.debug(
                "[ats:greenhouse] skipping posting %r without title",
                provider_job_id,
            )
            return None

        absolute_url = posting.get("absolute_url") or (
            f"https://boards.greenhouse.io/{identifier}/jobs/{provider_job_id}"
        )
        canonical = canonicalize_url(str(absolute_url))
        location = _location_names(posting)
        description = _strip_html(posting.get("content"))

        departments = [
            str(d.get("name"))
            for d in (posting.get("departments") or [])
            if isinstance(d, dict) and d.get("name")
        ]
        department = departments[0] if departments else None

        salary_min, salary_max, currency = _pay_from_ranges(
            posting.get("pay_input_ranges")
        )

        metadata = {
            "board_token": identifier,
            "provider_job_id": provider_job_id,
            "requisition_id": posting.get("requisition_id"),
            "departments": departments,
            "offices": posting.get("offices") or [],
            "metadata": posting.get("metadata"),
            "internal_job_id": posting.get("internal_job_id"),
        }
        # Avoid huge payloads: keep raw structures small (offices list is
        # already bounded per posting; content lives in description).

        return NormalizedJob(
            provider=self.name,
            canonical_url=canonical,
            title=title[:255],
            company=company,
            external_job_id=provider_job_id,
            description=description or None,
            location=location or None,
            remote=_is_remote(location),
            employment_type=None,  # list endpoint does not expose it
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency,
            skills=[],
            application_url=str(absolute_url),
            application_provider=self.name,
            source_metadata={
                k: v for k, v in metadata.items() if v not in (None, [], {})
            },
            parser_version=PARSER_VERSION,
            department=department,
            team=None,
            workplace_type="remote" if _is_remote(location) else None,
            job_level=None,
            job_url=str(absolute_url),
            published_at=None,
            updated_at=str(posting.get("updated_at") or "") or None,
            board_token=identifier,
        )
