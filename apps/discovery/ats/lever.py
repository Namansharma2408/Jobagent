"""Lever provider.

Official interface (verified against Lever's official Postings API docs
at https://github.com/Lever/postings-api):

    GET https://api.lever.co/v0/postings/{SITE}?mode=json&skip=X&limit=Y
    GET https://api.eu.lever.co/v0/postings/{SITE}?mode=json  (EU instance)

- Public: no authentication for GET list/detail.
- Paginated via ``skip``/``limit``; single posting via
  ``GET /v0/postings/{SITE}/{POSTING_ID}``.
- List fields: id, text, categories{location, commitment, team,
  department, allLocations}, country, description/descriptionPlain,
  hostedUrl, applyUrl, workplaceType (unspecified|on-site|remote|hybrid),
  salaryRange{currency, interval, min, max}.

Public job URL: ``hostedUrl``; application URL: ``applyUrl`` (falls back
to ``hostedUrl``). EU-hosted sites are retried once against the EU base
when the global base returns 404.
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

GLOBAL_BASE = "https://api.lever.co/v0/postings"
EU_BASE = "https://api.eu.lever.co/v0/postings"
PAGE_LIMIT = 100
MAX_PAGES = 50
PARSER_VERSION = "ats_lever_v1"


def _strip_html(text: str | None) -> str:
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", cleaned).strip()


def _locations(categories: dict[str, Any]) -> str:
    parts: list[str] = []
    primary = categories.get("location")
    if primary:
        parts.append(str(primary))
    for loc in categories.get("allLocations") or []:
        if loc and str(loc) not in parts:
            parts.append(str(loc))
    return ", ".join(p.strip() for p in parts if str(p).strip())


def _is_remote(location: str, workplace: str | None) -> bool | None:
    if (workplace or "").lower() == "remote":
        return True
    if not location:
        return None
    return True if "remote" in location.lower() else False


@register_ats_provider("lever")
class LeverProvider(ATSProvider):
    name = "lever"
    # Postings carry workplaceType, commitment, department/team and
    # salaryRange (when the company publishes it). Bulk listing only.
    capabilities = frozenset(
        {
            "location_filter",
            "remote_filter",
            "employment_type_filter",
            "department_filter",
            "compensation",
            "application_url",
        }
    )

    # -- discovery ---------------------------------------------------

    def discover_jobs(
        self, company: str, identifier: str
    ) -> list[NormalizedJob]:
        site = (identifier or "").strip()
        if not site:
            raise ATSConfigurationError(self.name, "empty Lever site name")
        raw = self._fetch_all_pages(site)
        jobs: list[NormalizedJob] = []
        for posting in raw:
            try:
                normalized = self.normalize_posting(
                    posting, company=company, identifier=site
                )
            except Exception as exc:
                logger.warning(
                    "[ats:lever] skipping malformed posting for site %r: "
                    "%s: %s",
                    site,
                    type(exc).__name__,
                    exc,
                )
                continue
            if normalized is not None:
                jobs.append(normalized)
        logger.info(
            "[ats:lever] site=%r company=%r jobs=%d", site, company, len(jobs)
        )
        return jobs

    def _fetch_all_pages(self, site: str) -> list[dict[str, Any]]:
        """Paginate global base; fall back to EU base once on 404."""
        try:
            return self._paginate(f"{GLOBAL_BASE}/{site}")
        except ATSConfigurationError:
            # Unknown on global — may be an EU-hosted site. One fallback
            # attempt keeps behavior correct without doubling traffic.
            logger.info(
                "[ats:lever] site %r not on global base, trying EU base", site
            )
            return self._paginate(f"{EU_BASE}/{site}")

    def _paginate(self, base_url: str) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        skip = 0
        for _ in range(MAX_PAGES):
            def _fetch(skip: int = skip) -> Any:  # noqa: B023
                return get_json(
                    self._session,
                    base_url,
                    provider=self.name,
                    timeout_s=self._timeout_s,
                    params={"mode": "json", "skip": skip, "limit": PAGE_LIMIT},
                )

            page = self.fetch_with_retry(_fetch)
            if not isinstance(page, list):
                raise ATSConfigurationError(
                    self.name,
                    f"unexpected Lever response shape for {base_url!r}",
                )
            collected.extend(p for p in page if isinstance(p, dict))
            if len(page) < PAGE_LIMIT:
                break
            skip += PAGE_LIMIT
        return collected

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
        title = str(posting.get("text") or "").strip()
        if not title:
            return None

        categories = posting.get("categories") or {}
        if not isinstance(categories, dict):
            categories = {}
        location = _locations(categories)
        workplace = posting.get("workplaceType")
        workplace_norm = str(workplace).lower() if workplace else None

        description = posting.get("descriptionPlain") or _strip_html(
            posting.get("description")
        )
        salary = posting.get("salaryRange") or {}
        salary_min = salary.get("min") if isinstance(salary, dict) else None
        salary_max = salary.get("max") if isinstance(salary, dict) else None
        currency = salary.get("currency") if isinstance(salary, dict) else None
        try:
            salary_min_f = float(salary_min) if salary_min is not None else None
        except (TypeError, ValueError):
            salary_min_f = None
        try:
            salary_max_f = float(salary_max) if salary_max is not None else None
        except (TypeError, ValueError):
            salary_max_f = None

        hosted_url = posting.get("hostedUrl") or (
            f"https://jobs.lever.co/{identifier}/{provider_job_id}"
        )
        apply_url = posting.get("applyUrl") or hosted_url
        canonical = canonicalize_url(str(hosted_url))

        commitment = categories.get("commitment")
        team = categories.get("team")
        department = categories.get("department")

        return NormalizedJob(
            provider=self.name,
            canonical_url=canonical,
            title=title[:255],
            company=company,
            external_job_id=provider_job_id,
            description=(description.strip() or None) if description else None,
            location=location or None,
            remote=_is_remote(location, str(workplace or "")),
            employment_type=str(commitment) if commitment else None,
            salary_min=salary_min_f,
            salary_max=salary_max_f,
            currency=str(currency) if currency else None,
            skills=[],
            application_url=str(apply_url),
            application_provider=self.name,
            source_metadata={
                k: v
                for k, v in {
                    "site": identifier,
                    "provider_job_id": provider_job_id,
                    "team": team,
                    "department": department,
                    "country": posting.get("country"),
                    "workplace_type": workplace_norm,
                }.items()
                if v not in (None, "", [], {})
            },
            parser_version=PARSER_VERSION,
            department=str(department) if department else None,
            team=str(team) if team else None,
            workplace_type=workplace_norm,
            job_level=None,
            job_url=str(hosted_url),
            published_at=str(posting.get("createdAt") or "") or None,
            updated_at=None,
            board_token=identifier,
        )
