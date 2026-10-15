"""Ashby provider.

Official interface (verified against the Ashby public Job Posting API
docs — ``GET https://api.ashbyhq.com/posting-api/job-board/{BOARD}``):

    GET https://api.ashbyhq.com/posting-api/job-board/{BOARD_NAME}?includeCompensation=true

- Public: no authentication.
- No pagination: one response carries all published jobs.
- Job fields: id, title, location, secondaryLocations[{location}],
  department, team, employmentType (FullTime|PartTime|Intern|Contract|
  Temporary), isListed (false => direct-link only), isRemote,
  workplaceType, descriptionHtml, descriptionPlain, publishedAt,
  address{postalAddress}, jobUrl, applyUrl.
- Compensation (with ``includeCompensation=true``): per-job
  ``compensationTiers`` / ``summaryComponents`` entries with
  ``compensationType == "Salary"`` carrying minValue/maxValue/
  currencyCode. Shapes vary slightly over time, so parsing is defensive
  across the known layouts.

Board name = last path segment of the hosted board
(``https://jobs.ashbyhq.com/{BOARD}``).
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

POSTING_API = "https://api.ashbyhq.com/posting-api/job-board"
PARSER_VERSION = "ats_ashby_v1"


def _strip_html(text: str | None) -> str:
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", cleaned).strip()


def _locations(posting: dict[str, Any]) -> str:
    parts: list[str] = []
    primary = posting.get("location")
    if primary and str(primary).strip():
        parts.append(str(primary).strip())
    for extra in posting.get("secondaryLocations") or []:
        if not isinstance(extra, dict):
            continue
        loc = extra.get("location")
        if loc and str(loc).strip() and str(loc).strip() not in parts:
            parts.append(str(loc).strip())
    return ", ".join(parts)


def _salary_from_posting(
    posting: dict[str, Any],
) -> tuple[float | None, float | None, str | None]:
    """Extract (min, max, currency) from Ashby compensation layouts."""
    candidates: list[dict[str, Any]] = []
    for key in ("summaryComponents", "compensationTiers"):
        bucket = posting.get(key)
        if isinstance(bucket, list):
            candidates.extend(c for c in bucket if isinstance(c, dict))
    comp = posting.get("compensation")
    if isinstance(comp, dict):
        for key in ("summaryComponents", "compensationTiers"):
            bucket = comp.get(key)
            if isinstance(bucket, list):
                candidates.extend(c for c in bucket if isinstance(c, dict))
        # Some layouts nest components inside tiers.
        for tier in comp.get("compensationTiers") or []:
            if isinstance(tier, dict):
                for component in tier.get("components") or []:
                    if isinstance(component, dict):
                        candidates.append(component)
    for tier in posting.get("compensationTiers") or []:
        if isinstance(tier, dict):
            for component in tier.get("components") or []:
                if isinstance(component, dict):
                    candidates.append(component)

    for entry in candidates:
        if str(entry.get("compensationType") or "").lower() != "salary":
            continue
        try:
            lo = entry.get("minValue")
            hi = entry.get("maxValue")
            lo_f = float(lo) if lo is not None else None
            hi_f = float(hi) if hi is not None else None
        except (TypeError, ValueError):
            continue
        if lo_f is None and hi_f is None:
            continue
        currency = entry.get("currencyCode") or entry.get("currency")
        return lo_f, hi_f, str(currency) if currency else None
    return None, None, None


@register_ats_provider("ashby")
class AshbyProvider(ATSProvider):
    name = "ashby"
    # Postings carry location, employmentType, department, compensation
    # and publishedAt. Bulk listing only; unlisted jobs are skipped.
    capabilities = frozenset(
        {
            "location_filter",
            "remote_filter",
            "employment_type_filter",
            "department_filter",
            "compensation",
            "published_at",
            "application_url",
        }
    )

    # -- discovery ---------------------------------------------------

    def discover_jobs(
        self, company: str, identifier: str
    ) -> list[NormalizedJob]:
        board = (identifier or "").strip()
        if not board:
            raise ATSConfigurationError(self.name, "empty Ashby board name")
        url = f"{POSTING_API}/{board}"

        def _fetch() -> Any:
            return get_json(
                self._session,
                url,
                provider=self.name,
                timeout_s=self._timeout_s,
                params={"includeCompensation": "true"},
            )

        payload = self.fetch_with_retry(_fetch)
        if not isinstance(payload, dict) or not isinstance(
            payload.get("jobs"), list
        ):
            raise ATSConfigurationError(
                self.name,
                f"unexpected Ashby response shape for board {board!r}",
            )
        jobs: list[NormalizedJob] = []
        for posting in payload["jobs"]:
            try:
                # Unlisted jobs are direct-link only; skip them in bulk
                # discovery (matches the existing ats.py behavior).
                if isinstance(posting, dict) and posting.get("isListed") is False:
                    continue
                normalized = self.normalize_posting(
                    posting, company=company, identifier=board
                )
            except Exception as exc:
                logger.warning(
                    "[ats:ashby] skipping malformed posting for board %r: "
                    "%s: %s",
                    board,
                    type(exc).__name__,
                    exc,
                )
                continue
            if normalized is not None:
                jobs.append(normalized)
        logger.info(
            "[ats:ashby] board=%r company=%r jobs=%d", board, company, len(jobs)
        )
        return jobs

    # -- normalization -----------------------------------------------

    def normalize_posting(
        self, posting: dict, *, company: str, identifier: str
    ) -> NormalizedJob | None:
        if not isinstance(posting, dict):
            return None
        raw_id = posting.get("id")
        if not raw_id or not str(raw_id).strip():
            return None
        provider_job_id = str(raw_id).strip()
        title = str(posting.get("title") or "").strip()
        if not title:
            return None

        job_url = posting.get("jobUrl") or (
            f"https://jobs.ashbyhq.com/{identifier}/{provider_job_id}"
        )
        apply_url = posting.get("applyUrl") or job_url
        canonical = canonicalize_url(str(job_url))

        location = _locations(posting)
        description = posting.get("descriptionPlain") or _strip_html(
            posting.get("descriptionHtml")
        )
        salary_min, salary_max, currency = _salary_from_posting(posting)

        is_remote = posting.get("isRemote")
        remote: bool | None
        if is_remote is True or (
            isinstance(location, str) and "remote" in location.lower()
        ):
            remote = True
        elif is_remote is False:
            remote = False
        else:
            remote = None

        employment_type = posting.get("employmentType")
        workplace = posting.get("workplaceType")
        department = posting.get("department")
        team = posting.get("team")

        return NormalizedJob(
            provider=self.name,
            canonical_url=canonical,
            title=title[:255],
            company=company,
            external_job_id=provider_job_id,
            description=(description.strip() or None) if description else None,
            location=location or None,
            remote=remote,
            employment_type=str(employment_type) if employment_type else None,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=str(currency) if currency else None,
            skills=[],
            application_url=str(apply_url),
            application_provider=self.name,
            source_metadata={
                k: v
                for k, v in {
                    "board": identifier,
                    "provider_job_id": provider_job_id,
                    "department": department,
                    "team": team,
                    "is_listed": posting.get("isListed"),
                    "is_remote": posting.get("isRemote"),
                }.items()
                if v not in (None, "", [], {})
            },
            parser_version=PARSER_VERSION,
            department=str(department) if department else None,
            team=str(team) if team else None,
            workplace_type=str(workplace) if workplace else None,
            job_level=None,
            job_url=str(job_url),
            published_at=str(posting.get("publishedAt") or "") or None,
            updated_at=None,
            board_token=identifier,
        )
