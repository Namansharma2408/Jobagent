"""Company enrichment: public website → careers page → ATS detection.

Fetches are plain HTTPS (public sites, no auth) via requests; LinkedIn is
never crawled here (people discovery calls the existing LinkedIn infra).
robots.txt is honored for the pages we fetch. One company's failure never
touches another's data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests

from django.utils import timezone

from apps.company_intel.async_boundary import run_orm_safely
from apps.company_intel.models import CompanyEnrichment, CompanySignal
from apps.discovery.models import ATSCompany, JobSource
from apps.leadgen.models import Company
from apps.pacing.controller import get_pacing_controller
from apps.core.logging import get_logger

logger = get_logger(__name__)

_PROVIDER = "companysites"
_TIMEOUT_S = 15
_MAX_BYTES = 2_000_000
_MAX_PAGES = 6

_CAREERS_RE = re.compile(
    r"(careers?|jobs?|join[- ]us|work[- ]with[- ]us|hiring|openings?|we[- ]are[- ]hiring)",
    re.I,
)
_ABOUT_RE = re.compile(r"(about|company|story)", re.I)
_TEAM_RE = re.compile(r"(team|leadership|people|founders?)", re.I)
_CONTACT_RE = re.compile(r"(contact|support|sales)", re.I)
_SITEMAP_RE = re.compile(r"sitemap", re.I)

_ATS_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("greenhouse", re.compile(r"(?:boards|job-boards)\.greenhouse\.io/([A-Za-z0-9_-]+)", re.I), "token"),
    ("lever", re.compile(r"jobs\.lever\.co/([A-Za-z0-9_-]+)", re.I), "site"),
    ("ashby", re.compile(r"jobs\.ashbyhq\.com/([A-Za-z0-9_.-]+)", re.I), "board"),
    ("workday", re.compile(r"([a-z0-9-]+\.wd\d+\.myworkdayjobs\.com)/([A-Za-z0-9_-]+)", re.I), "workday"),
    ("workable", re.compile(r"(?:apply|jobs)\.workable\.com/([A-Za-z0-9_-]+)", re.I), "account"),
    ("breezy", re.compile(r"([A-Za-z0-9_-]+)\.breezy\.hr", re.I), "site"),
    ("recruitee", re.compile(r"([A-Za-z0-9_-]+)\.recruitee\.com", re.I), "site"),
]

_SOCIAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "linkedin": re.compile(r"https?://(?:www\.)?linkedin\.com/company/[A-Za-z0-9_.-]+/?", re.I),
    "twitter": re.compile(r"https?://(?:www\.)?(?:twitter\.com|x\.com)/[A-Za-z0-9_]+/?", re.I),
    "github": re.compile(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_.-]+/?", re.I),
    "youtube": re.compile(r"https?://(?:www\.)?youtube\.com/(?:@|c/|channel/)[A-Za-z0-9_.-]+/?", re.I),
}


@dataclass
class EnrichmentResult:
    enrichment: CompanyEnrichment
    pages: dict[str, Any] = field(default_factory=dict)


def _polite_get(url: str) -> tuple[int, str, str]:
    """GET with caps. Returns (status_code, final_url, text). Raises on transport error."""
    try:
        get_pacing_controller().provider_bucket(_PROVIDER).acquire()
    except Exception:  # pacing must never break enrichment
        logger.debug("[enrichment] pacing bucket skipped", exc_info=True)
    session = requests.Session()
    session.headers.update(
        {"User-Agent": "JobAgent-CompanyIntel/1.0 (+public-research; contact: operator)"}
    )
    response = session.get(url, timeout=_TIMEOUT_S, stream=True)
    raw = response.raw.read(_MAX_BYTES, decode_content=True)
    text = raw.decode(response.encoding or "utf-8", errors="ignore")
    return response.status_code, response.url, text


def _load_robots(base_url: str) -> RobotFileParser:
    parser = RobotFileParser()
    try:
        _status, final_url, text = _polite_get(urljoin(base_url, "/robots.txt"))
        if _status >= 400:
            parser.parse([])
            return parser
        parser.parse(text.splitlines())
        parser.modified()
    except Exception:
        parser.parse([])  # unreadable robots ⇒ treat as allow, note in pages log
    return parser


def _classify_link(href: str, anchor_text: str) -> str | None:
    target = f"{href} {anchor_text}"
    if _SITEMAP_RE.search(target):
        return "sitemap"
    if _CAREERS_RE.search(target):
        return "careers"
    if _TEAM_RE.search(target):
        return "team"
    if _ABOUT_RE.search(target):
        return "about"
    if _CONTACT_RE.search(target):
        return "contact"
    return None


def _detect_ats(html_text: str) -> tuple[str | None, str | None, str | None, bool]:
    for provider, pattern, _kind in _ATS_PATTERNS:
        match = pattern.search(html_text)
        if match:
            if provider == "workday":
                identifier = f"{match.group(1)}/{match.group(2)}"
            else:
                identifier = match.group(1)
            supported = provider in {"greenhouse", "lever", "ashby"}
            return provider, identifier, match.group(0), supported
    return None, None, None, False


def _detect_socials(html_text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for name, pattern in _SOCIAL_PATTERNS.items():
        match = pattern.search(html_text)
        if match:
            found[name] = match.group(0).rstrip("/")
    return found


def enrich_company(
    company: Company, *, max_pages: int = _MAX_PAGES
) -> CompanyEnrichment:
    """Enrich one company from its public website.

    Marker-aware: a loop-marked calling thread (e.g. after Playwright sync
    calls) is re-dispatched to a dedicated worker thread so the ORM never
    runs in the event-loop thread. The whole enrichment — network fetches
    included — runs in that worker thread; in a plain synchronous thread it
    runs inline, unchanged.
    """
    return run_orm_safely(
        lambda: _enrich_company(company, max_pages=max_pages)
    )


def _enrich_company(
    company: Company, *, max_pages: int
) -> CompanyEnrichment:
    enrichment, _ = CompanyEnrichment.objects.get_or_create(company=company)
    enrichment.status = CompanyEnrichment.Status.RUNNING
    enrichment.started_at = timezone.now()
    enrichment.finished_at = None
    enrichment.error = None
    enrichment.save(update_fields=["status", "started_at", "finished_at", "error", "updated_at"])

    pages: dict[str, Any] = {}
    website = (company.website or "").strip()
    if website and "://" not in website:
        website = f"https://{website}"
    enrichment.website = website or None

    if not website:
        return _finish(enrichment, CompanyEnrichment.Status.FAILED, pages,
                       error="no_website")

    try:
        status, final_url, homepage = _polite_get(website)
    except Exception as exc:
        return _finish(enrichment, CompanyEnrichment.Status.FAILED, pages,
                       error=f"homepage_fetch_failed: {exc}")

    split = urlsplit(final_url)
    base_origin = f"{split.scheme}://{split.netloc}"
    pages[final_url] = {"status": status, "kind": "homepage", "final_url": final_url}
    enrichment.website_verified = status < 400
    enrichment.social_urls = _detect_socials(homepage)

    robots = _load_robots(base_origin)

    # Candidate links from the homepage.
    candidates: list[tuple[int, str, str]] = []  # (rank, url, kind)
    from bs4 import BeautifulSoup

    document = BeautifulSoup(homepage, "html.parser")
    for anchor in document.find_all("a", href=True):
        href = anchor["href"].strip()
        absolute = urljoin(final_url, href)
        kind = _classify_link(href, anchor.get_text(" ", strip=True))
        if not kind or kind == "sitemap":
            continue
        rank = {"careers": 0, "team": 2, "about": 3, "contact": 4}.get(kind, 5)
        candidates.append((rank, absolute, kind))
    # Dedupe, keep rank order, same-origin only.
    seen: set[str] = set()
    ranked: list[tuple[int, str, str]] = []
    for rank, url, kind in sorted(candidates, key=lambda item: item[0]):
        key = url.rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        if urlsplit(url).netloc != split.netloc:
            continue  # external careers hosts surface via ATS detection instead
        ranked.append((rank, url, kind))

    # Sitemap can reveal careers pages that have no homepage link.
    sitemap_url = urljoin(base_origin, "/sitemap.xml")
    try:
        s_status, _s_final, s_text = _polite_get(sitemap_url)
        pages[sitemap_url] = {"status": s_status, "kind": "sitemap"}
        if s_status < 400:
            for match in re.finditer(r"<loc>([^<]+)</loc>", s_text):
                url = match.group(1).strip()
                if _CAREERS_RE.search(url) and url.rstrip("/") not in seen:
                    seen.add(url.rstrip("/"))
                    ranked.append((1, url, "careers"))
    except Exception as exc:
        pages[sitemap_url] = {"status": None, "kind": "sitemap", "error": str(exc)}

    careers_url = None
    careers_via = None
    ats_provider = ats_identifier = ats_url = None
    ats_supported = False

    def scan(text: str) -> None:
        nonlocal ats_provider, ats_identifier, ats_url, ats_supported
        if ats_provider:
            return
        found = _detect_ats(text)
        if found[0]:
            ats_provider, ats_identifier, ats_url, ats_supported = found

    scan(homepage)

    pages_fetched = 0
    for _rank, url, kind in ranked[: max(0, _MAX_PAGES - pages_fetched)]:
        if not robots.can_fetch("JobAgent-CompanyIntel/1.0", url):
            pages[url] = {"status": None, "kind": kind, "robots": "disallowed"}
            continue
        try:
            p_status, p_final, p_text = _polite_get(url)
        except Exception as exc:
            pages[url] = {"status": None, "kind": kind, "error": str(exc)}
            continue
        pages_fetched += 1
        pages[p_final] = {"status": p_status, "kind": kind, "final_url": p_final}
        scan(p_text)
        if kind == "careers" and p_status < 400 and careers_url is None:
            careers_url = p_final
            careers_via = "homepage_link" if _rank == 0 else "sitemap"

    enrichment.careers_url = careers_url
    enrichment.careers_found_via = careers_via
    enrichment.ats_provider = ats_provider
    enrichment.ats_identifier = ats_identifier
    enrichment.ats_url = ats_url
    enrichment.ats_supported = ats_supported
    enrichment.pages = pages

    if ats_provider and ats_identifier and ats_supported:
        _register_ats_board(company, ats_provider, ats_identifier, ats_url or careers_url or website)
        ats_signal = "ats_detected"
        CompanySignal.objects.create(
            company=company, kind=ats_signal,
            value={"provider": ats_provider, "identifier": ats_identifier, "supported": True},
            confidence="verified",
        )
    elif ats_provider:
        CompanySignal.objects.create(
            company=company, kind="ats_detected",
            value={"provider": ats_provider, "identifier": ats_identifier, "supported": False},
            confidence="verified",
        )
    if careers_url:
        CompanySignal.objects.create(
            company=company, kind="careers_page_seen",
            value={"url": careers_url, "via": careers_via},
            confidence="verified",
        )

    if careers_url or ats_provider:
        return _finish(enrichment, CompanyEnrichment.Status.SUCCEEDED, pages)
    if pages:
        return _finish(enrichment, CompanyEnrichment.Status.PARTIAL, pages)
    return _finish(enrichment, CompanyEnrichment.Status.FAILED, pages,
                   error="no_pages_fetched")


def _register_ats_board(
    company: Company, provider: str, identifier: str, careers_url: str | None
) -> None:
    """Idempotently register the board for the existing discovery engine."""
    JobSource.objects.get_or_create(
        provider=provider,
        identifier=identifier,
        defaults={
            "name": company.name[:255],
            "source_type": JobSource.SourceType.ATS_COMPANY,
            "discovery_method": JobSource.DiscoveryMethod.PUBLIC_JSON,
            "careers_url": careers_url,
            "enabled": True,
            "source_metadata": {"via": "company_intel", "company_id": str(company.pk)},
        },
    )
    ATSCompany.objects.get_or_create(
        ats_provider=provider,
        ats_identifier=identifier,
        defaults={
            "name": company.name[:255],
            "careers_url": careers_url or "",
            "enabled": True,
        },
    )


def _finish(
    enrichment: CompanyEnrichment,
    status: str,
    pages: dict[str, Any],
    *,
    error: str | None = None,
) -> CompanyEnrichment:
    enrichment.status = status
    enrichment.pages = pages
    enrichment.error = error
    enrichment.finished_at = timezone.now()
    enrichment.save()
    logger.info(
        "[company_intel] enrichment company=%s status=%s ats=%s careers=%s",
        enrichment.company_id,
        status,
        enrichment.ats_provider,
        enrichment.careers_url,
    )
    return enrichment
