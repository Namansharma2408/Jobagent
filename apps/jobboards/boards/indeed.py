"""Indeed board adapter — authorized, human-supervised BROWSER discovery.

STATUS (verified 2026-10-17, see ``docs/indeed_integration.md``):
Indeed's Terms of Service prohibit automated access, scraping and
automated Indeed Apply without express written permission, and its
``robots.txt`` disallows ``/viewjob``, ``/rc/`` and ``/pagead/`` for all
agents. No authorized job-seeker search API exists, so the generic ATS
provider (``apps/discovery/ats/indeed.py``) stays a fail-closed boundary
and performs no network calls at all.

What this module implements is the *authorized browser* route: the
operator explicitly enables it with ``JOBAGENT_INDEED_AUTHORIZED_BROWSER=1``
and the board drives the operator's own visible, signed-in Chrome session.
The switch is off by default and every live entry point fails closed
(:class:`IndeedAccessBlocked`) while it is off.

Two independent guards exist, on purpose:

* discovery  — ``JOBAGENT_INDEED_AUTHORIZED_BROWSER=1`` (default: off)
* submission — ``JOBAGENT_INDEED_AUTHORIZED_APPLY=1`` (default: off) *in
  addition to* the discovery switch. Enabling discovery therefore never
  enables automated Indeed Apply.

Credential handling: this module never types credentials into a login
form. When a session is missing, the browser is left visible and the
operator signs in manually (``main.py --browser-login``).

The parsing surfaces below remain pure/offline and are usable without a
browser:

- ``parse_search_html`` / ``card_dict_to_job`` (repo ``indeed.html`` fixture)
- ``IndeedBoard._parse_card`` / ``IndeedBoard._extract_cards`` / ``_build_search_url``
- URL/id helpers, state detectors, salary extraction
- ``classify_indeed_session`` (session classification)

Historical context (pre-disablement): the adapter parsed an Indeed India
SERP fixture where cards carry their id in ``data-jk`` (sponsored cards
have no ``jk=`` in href), and the apply flow followed
``smartapply.indeed.com`` popups.
"""

from __future__ import annotations

import json
import os
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import quote, urlencode, urlparse

from playwright.sync_api import Page

from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    board_config_overrides,
    register_board,
)

from apps.jobboards.remote_filter import check_job_remote
from apps.jobboards.rate_limit import SourceRateLimited
from apps.jobboards.search import JobCard, parse_salary


# ============================================================
# Authorization boundary (fail-closed)
# ============================================================

INDEED_INTEGRATION_DOC = "docs/indeed_integration.md"

INDEED_BLOCKED_MESSAGE = (
    "Indeed live browser flows are disabled: Indeed's Terms of Service "
    "prohibit automated access / scraping / automated Indeed Apply "
    "without express written permission, and robots.txt disallows "
    "/viewjob, /rc/ and /pagead/ for all agents. No authorized job-seeker "
    "search API exists; the Indeed MCP server is beta and "
    "Claude-Connector-only. See "
    f"{INDEED_INTEGRATION_DOC} for the verification record and the exact "
    "authorization required before re-enabling anything network-facing."
)

APPLY_BLOCKED_MESSAGE = (
    "Indeed application submission is disabled. Authorized browser mode "
    "(JOBAGENT_INDEED_AUTHORIZED_BROWSER=1) permits human-supervised "
    "DISCOVERY only; automated Indeed Apply is separately prohibited by "
    "Indeed's Terms of Service and needs its own reviewed opt-in "
    "(JOBAGENT_INDEED_AUTHORIZED_APPLY=1), which this repository does "
    f"not enable. See {INDEED_INTEGRATION_DOC}."
)


class IndeedAccessBlocked(RuntimeError):
    """Raised when a live Indeed browser flow is attempted while disabled."""


class IndeedSessionBlocked(RuntimeError):
    """Raised when Indeed itself refuses the request.

    Distinct from :class:`IndeedAccessBlocked`: this exception means the
    *site* answered with a checkpoint / access denial / rate limit, not
    that the code-level guard is closed. ``state`` carries the
    classification and ``retryable`` says whether a later run may retry.
    """

    def __init__(
        self,
        message: str,
        *,
        state: str,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.state = state
        self.retryable = retryable


class IndeedBrowserClosed(RuntimeError):
    """Raised when the browser page the board drives is closed mid-run.

    The browser is visible in the authorized browser mode, so the
    operator can close it. That is a state, not a failure: the source
    stops instead of retrying against a dead page.
    """


def indeed_authorized_browser_enabled() -> bool:
    """Browser mode requires an explicit environment opt-in."""
    value = os.getenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "")
    return value.strip().lower() in {"1", "true", "yes", "on"}


def indeed_authorized_apply_enabled() -> bool:
    """Automated application submission requires its own explicit opt-in."""
    value = os.getenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", "")
    return value.strip().lower() in {"1", "true", "yes", "on"}

def assert_live_indeed_access_authorized() -> None:
    """Raise unless authorized browser mode is explicitly enabled.

    The guard remains fail-closed by default. Enabling it is an operator
    decision (``JOBAGENT_INDEED_AUTHORIZED_BROWSER=1``) and still does
    not authorize CAPTCHA bypass or application submission.
    """
    if indeed_authorized_browser_enabled():
        return
    raise IndeedAccessBlocked(INDEED_BLOCKED_MESSAGE)


def assert_indeed_apply_authorized() -> None:
    """Raise unless BOTH the browser switch and the apply switch are on."""
    if (
        indeed_authorized_browser_enabled()
        and indeed_authorized_apply_enabled()
    ):
        return
    raise IndeedAccessBlocked(APPLY_BLOCKED_MESSAGE)


# ============================================================
# Constants
# ============================================================

TAG = "[indeed]"

HOME_URL = "https://www.indeed.com/"

SEARCH_BASE = "https://www.indeed.com/jobs"

JOB_URL_BASE = "https://www.indeed.com/viewjob?jk="

LOGIN_URL_MARKERS = (
    "/account/login",
)

CARD_SELECTORS = (
    "div.job_seen_beacon",
)

# Broad on purpose: real SERP uses h3.jobTitle + a.jcs-JobTitle.
# The legacy "h2 ... /viewjob" selector is kept as a fallback so old
# fixtures/tests still resolve.
LINK_SELECTORS = (
    "a.jcs-JobTitle",
    "h3.jobTitle a",
    "h2.jobTitle a",
    "a[href*='jk=']",
)
LINK_SELECTOR = "h2.jobTitle a[href*='/viewjob?jk='], h3.jobTitle a, a.jcs-JobTitle"

COMPANY_SELECTORS = (
    "span[data-testid='company-name']",
    ".companyName",
)

LOCATION_SELECTORS = (
    "div[data-testid='text-location']",
    ".companyLocation",
)

APPLY_BUTTON_SELECTORS = (
    "#indeedApplyButton",
    "div.jobsearch-IndeedApplyButton button",
    "div.jobsearch-IndeedApplyButton a",
    "button[id*='applyButton']",
    "a[href*='smartapply.indeed.com']",
)

CHALLENGE_MARKERS = (
    "robot check",
    "verify you are human",
    "unusual traffic",
    "checkpoint",
    # Cloudflare's interstitial ("Just a moment...", "Additional
    # Verification Required"). Detected, never bypassed.
    "just a moment",
    "additional verification required",
    "checking your browser",
    "enable javascript and cookies to continue",
    # A real captcha challenge asks for an ACTION. The bare word
    # "captcha" is deliberately NOT a marker: Indeed's footer carries a
    # legal notice that contains it on every page ("This site is
    # protected by reCAPTCHA ..."), so matching it turned every rendered
    # page into a checkpoint.
    "i'm not a robot",
    "i am not a robot",
    "select all images",
    "solve the captcha",
    "complete the captcha",
    "enter the characters you see",
)

#: Legal / footer sentences that contain challenge words without being
#: a challenge. They are removed before the markers are matched.
LEGAL_NOTICE_PATTERNS = (
    "this site is protected by recaptcha",
    "privacy choices",
    "google privacy policy and terms of service apply",
)

ALREADY_APPLIED_MARKERS = (
    "you already applied",
    "you've already applied",
    "application submitted",
    "applied on",
)

EXPIRED_MARKERS = (
    "job has expired",
    "job is no longer available",
    "no longer accepting applications",
    "this job is no longer",
)

SUCCESS_MARKERS = (
    "application submitted",
    "thanks for applying",
    "successfully applied",
    "your application has been submitted",
    "application complete",
)

SUBMIT_PATTERNS = (
    r"^submit(\s+application)?$",
    r"^apply\s*$",
)

PROGRESS_PATTERNS = (
    r"next",
    r"continue",
    r"submit application",
    r"review",
)

# Buttons that must never be mistaken for Apply.
APPLY_EXCLUDED_PATTERNS = (
    r"save(\s+job)?",
    r"follow",
    r"share",
    r"report",
)


# ============================================================
# Session classification (pure)
# ============================================================
#
# The rendered Indeed page is classified into exactly one state so a
# genuine access restriction is never confused with the code-level
# guard (``IndeedAccessBlocked``) and so no state is ever guessed as
# "usable" without evidence.

SESSION_USABLE = "usable"
SESSION_LOGIN_REQUIRED = "login_required"
SESSION_CHECKPOINT = "checkpoint"
SESSION_ACCESS_DENIED = "access_denied"
SESSION_RATE_LIMITED = "rate_limited"
SESSION_UNKNOWN = "unknown"

#: Rate limiting wins over every other marker (it is transient and
#: retryable, unlike a checkpoint).
RATE_LIMIT_MARKERS = (
    "too many requests",
    "unusual traffic from your computer network",
    "you have been temporarily blocked",
    "too many requests from your device",
    "request rate threshold",
    "error 429",
)

#: Access denial: Indeed answered, but refused the request.
ACCESS_DENIED_MARKERS = (
    "access denied",
    "you don't have permission",
    "you do not have permission",
    "request blocked",
    "error 403",
)

#: Login wall on a *results/detail* page. A plain "Sign in" link in the
#: page chrome is NOT a login wall: Indeed serves public result cards to
#: signed-out visitors, so treating any sign-in link as a wall would
#: stop a perfectly usable search.
LOGIN_WALL_MARKERS = (
    "sign in to see jobs",
    "sign in to see job",
    "sign in to view jobs",
    "sign in to view this job",
    "log in to see jobs",
    "please sign in to continue",
    "you must be signed in",
    "sign in to apply",
)

#: Evidence that the visitor is *signed out*. This is reported, not
#: treated as a wall: Indeed still serves public result cards.
SIGNOUT_MARKERS = (
    "create an account or sign in",
    "sign in to see your personalised job recommendations",
    "sign in or create an account",
)


@dataclass(frozen=True)
class IndeedSession:
    """Classification of one rendered Indeed page."""

    state: str
    reason: str = ""
    retryable: bool = False

    @property
    def is_usable(self) -> bool:
        return self.state == SESSION_USABLE

    @property
    def requires_manual_login(self) -> bool:
        return self.state == SESSION_LOGIN_REQUIRED

    @property
    def is_checkpoint(self) -> bool:
        return self.state == SESSION_CHECKPOINT

    @property
    def is_access_denied(self) -> bool:
        return self.state == SESSION_ACCESS_DENIED

    @property
    def is_rate_limited(self) -> bool:
        return self.state == SESSION_RATE_LIMITED


def strip_legal_notice(text: str) -> str:
    """Remove Indeed's footer legal notice from a page body.

    The notice names reCAPTCHA on every page. Without removing it a
    normally rendered page matches the challenge markers and is
    reported as a checkpoint — which is what made every Indeed run end
    in ``blocked=checkpoint``.
    """
    lowered = (text or "").lower()
    for pattern in LEGAL_NOTICE_PATTERNS:
        lowered = lowered.replace(pattern, " ")
    return lowered



def classify_indeed_session(
    url: str = "",
    text: str = "",
    *,
    has_content: bool = False,
) -> IndeedSession:
    """Classify a rendered Indeed page from observable evidence only.

    Pure function (no browser) so it is unit-testable.

    Rate-limit markers take precedence even when expected page content
    has rendered. Challenge, access-denied, and login-wall markers are
    checked only when the expected content is missing, because ordinary
    Indeed pages may contain challenge-related scripts or sign-in links.

    ``has_content`` indicates that the content needed by the caller
    actually rendered (for example, job cards or a job description).
    A usable classification does not replace the caller's own content
    validation.
    """
    blob = f"{url or ''}\n{strip_legal_notice(text or '')}".lower()

    # Rate limiting takes precedence even when some content rendered.
    if any(marker in blob for marker in RATE_LIMIT_MARKERS):
        return IndeedSession(
            SESSION_RATE_LIMITED,
            "Indeed reported rate limiting for this request",
            retryable=True,
        )

    # Content is usable unless a rate limit was explicitly detected.
    # Avoid false positives from challenge-related words on normal pages.
    if has_content:
        return IndeedSession(SESSION_USABLE, "")

    if any(marker in blob for marker in CHALLENGE_MARKERS):
        return IndeedSession(
            SESSION_CHECKPOINT,
            "Indeed presented a verification checkpoint",
            retryable=False,
        )

    if any(marker in blob for marker in ACCESS_DENIED_MARKERS):
        return IndeedSession(
            SESSION_ACCESS_DENIED,
            "Indeed denied access to the requested page",
            retryable=False,
        )

    if any(marker in blob for marker in LOGIN_WALL_MARKERS):
        return IndeedSession(
            SESSION_LOGIN_REQUIRED,
            "Indeed requires a signed-in session for this page",
            retryable=False,
        )

    return IndeedSession(SESSION_USABLE, "")


# ============================================================
# Job detail extraction (browser, but every field optional)
# ============================================================

#: Description containers on the Indeed job page. The first selector
#: that renders wins; the longest visible match is kept.
JOB_DETAIL_DESCRIPTION_SELECTORS = (
    "#jobDescriptionText",
    "div.jobDescription",
    "[data-testid='job-description']",
    "div.jobDescriptionText",
)

JOB_DETAIL_TITLE_SELECTORS = (
    "h1.jobTitle",
    "div.jobTitle h1",
    "h1",
)

JOB_DETAIL_COMPANY_SELECTORS = (
    "[data-testid='company-name']",
    "div.companyName",
    ".companyName",
)

JOB_DETAIL_LOCATION_SELECTORS = (
    "[data-testid='text-location']",
    "div.companyLocation",
    ".companyLocation",
)

JOB_DETAIL_SALARY_SELECTORS = (
    "[data-testid='attribute_snippet_testid salary-snippet-container']",
    "div.salary-snippet-container",
    ".salaryText",
    "span.salaryText",
)

#: "30+ days ago", "Just posted", "Today" — posting age on the job page.
POSTED_AGE_RE = re.compile(
    r"(?:\bjust posted\b|\btoday\b|\b\d+\+?\s*(?:hours?|days?|weeks?|months?)\s+ago)",
    re.I,
)

EMPLOYMENT_TYPES = (
    "Full-time",
    "Part-time",
    "Contract",
    "Temporary",
    "Internship",
    "Per hour",
    "Other",
)

EMPLOYMENT_TYPE_RE = re.compile(
    r"\b(" + "|".join(re.escape(value) for value in EMPLOYMENT_TYPES) + r")\b",
    re.I,
)

#: Upper bound for one extracted description (defensive).
MAX_DESCRIPTION_CHARS = 40_000

#: Page titles that identify an interstitial / challenge page. A page
#: with such a title never renders result cards, so the wait can fail
#: fast instead of burning the full timeout.
RESTRICTION_TITLES = (
    "just a moment",
    "attention required",
    "access denied",
    "verifying you are human",
    "security check",
    "checking your browser",
    "too many requests",
)


# ============================================================
# Pure helpers (no browser) — unit testable
# ============================================================

def clean_text(text: str | None, limit: int = 0) -> str:
    """Collapse whitespace; optionally truncate."""
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if limit and len(cleaned) > limit:
        return cleaned[:limit]
    return cleaned


def job_id_from_href(href: str) -> str | None:
    """Extract the Indeed ``jk`` id from any known href shape."""
    if not href:
        return None
    match = re.search(r"[?&]jk=([A-Za-z0-9_-]+)", href)
    if match:
        return match.group(1)
    return None


def job_id_from_data_jk(data_jk: str | None) -> str | None:
    value = (data_jk or "").strip()
    if value and re.fullmatch(r"[A-Za-z0-9_-]{4,}", value):
        return value
    return None


def extract_job_id(href: str = "", data_jk: str | None = None) -> str | None:
    """Prefer the stable ``data-jk`` attribute, fall back to href."""
    return job_id_from_data_jk(data_jk) or job_id_from_href(href)


def canonical_job_url(job_id: str) -> str:
    return f"{JOB_URL_BASE}{job_id}"


def normalize_job_url(url: str, job_id: str = "") -> str:
    """Return the canonical viewjob URL when the id is known.

    Tracking-laden ``/rc/clk`` and ``/pagead/clk`` hrefs are never
    persisted: they expire and carry per-impression tokens.
    """
    resolved = job_id or job_id_from_href(url or "")
    if resolved:
        return canonical_job_url(resolved)
    return (url or "").strip()


def strip_new_badge(title: str) -> str:
    return re.sub(r"^(new|urgently hiring)\s+", "", title or "", flags=re.I).strip()


def build_search_url(keyword: str, location: str, page_number: int = 1) -> str:
    params: dict[str, str] = {"q": keyword or "", "l": location or ""}
    if page_number > 1:
        params["start"] = str(10 * (page_number - 1))
    return f"{SEARCH_BASE}?{urlencode(params, quote_via=quote)}"


def is_challenge_text(text: str, url: str = "") -> bool:
    blob = f"{text or ''} {url or ''}".lower()
    return any(marker in blob for marker in CHALLENGE_MARKERS)


def is_expired_text(text: str) -> bool:
    blob = (text or "").lower()
    return any(marker in blob for marker in EXPIRED_MARKERS)


def is_already_applied_text(text: str) -> bool:
    blob = (text or "").lower()
    return any(marker in blob for marker in ALREADY_APPLIED_MARKERS)


def is_success_text(text: str) -> bool:
    blob = (text or "").lower()
    return any(marker in blob for marker in SUCCESS_MARKERS)


def is_external_application_url(url: str) -> bool:
    """True when Apply left Indeed entirely (company site / ATS)."""
    try:
        host = urlparse(url or "").netloc.lower()
    except Exception:
        return False
    if not host or "." not in host:
        return False
    return not (
        host.endswith("indeed.com") or host.endswith("smartapply.indeed.com")
    )


def detect_application_provider_safe(url: str) -> str:
    try:
        from apps.external_applications.detector import (  # type: ignore
            detect_application_provider,
        )

        return str(detect_application_provider(url) or "")
    except Exception:
        return ""


def parse_search_html(html: str, keyword: str = "") -> list[dict[str, str]]:
    """Parse an Indeed SERP HTML document into raw job dicts.

    Pure function over ``indeed.html``-shaped markup. Used by the
    offline test suite and as the reference for the live DOM parser.
    """
    try:
        from bs4 import BeautifulSoup  # type: ignore
    except Exception:
        return []

    soup = BeautifulSoup(html or "", "html.parser")
    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for card in soup.select("div.job_seen_beacon"):
        anchor = card.select_one("a.jcs-JobTitle")
        if anchor is None:
            anchor = card.select_one("h3.jobTitle a, h2.jobTitle a")
        if anchor is None:
            continue
        job_id = extract_job_id(
            anchor.get("href") or "", anchor.get("data-jk")
        )
        if not job_id or job_id in seen:
            continue
        title = strip_new_badge(
            clean_text(anchor.get_text(" ", strip=True))
        )
        if not title:
            continue
        company_node = card.select_one(
            "span[data-testid='company-name'], .companyName"
        )
        company = clean_text(
            company_node.get_text(" ", strip=True) if company_node else ""
        )
        location_node = card.select_one(
            "div[data-testid='text-location'], .companyLocation"
        )
        location = clean_text(
            location_node.get_text(" ", strip=True) if location_node else ""
        )
        salary_node = card.select_one(
            "[data-testid='attribute_snippet_testid salary-snippet-container'],"
            " li[data-testid*='salary'], .salary-snippet-container"
        )
        salary_text = clean_text(
            salary_node.get_text(" ", strip=True) if salary_node else ""
        )
        if not salary_text:
            # Fall back to a constrained salary-looking fragment of the
            # card text (never the whole card blob).
            blob = clean_text(card.get_text(" ", strip=True))
            match = re.search(
                r"(?:₹|\$|Rs\.?|INR)\s*\d[\d,]*(?:\.\d+)?"
                r"(?:\s*-\s*(?:₹|\$|Rs\.?|INR)?\s*\d[\d,]*(?:\.\d+)?)?"
                r"\s*(?:a\s+)?(?:/|per\s+)?"
                r"(?:month|year|hour|week|annum|LPA|L\b|K\b)?",
                blob,
                re.I,
            )
            salary_text = clean_text(match.group(0)) if match else ""
        seen.add(job_id)
        results.append(
            {
                "job_id": job_id,
                "title": title,
                "company": company,
                "location": location,
                "salary": salary_text,
                "url": canonical_job_url(job_id),
                "keyword": keyword,
            }
        )
    return results


def card_dict_to_job(entry: dict[str, str], keyword: str = "") -> JobCard | None:
    """Convert a raw parsed dict into the shared JobCard model."""
    job_id = (entry.get("job_id") or "").strip()
    title = clean_text(entry.get("title", ""))[:200]
    if not job_id or not title:
        return None
    salary_text = entry.get("salary", "") or ""
    return JobCard(
        job_id=job_id,
        title=title,
        company=clean_text(entry.get("company", ""))[:160],
        url=normalize_job_url(entry.get("url", ""), job_id),
        salary_text=salary_text,
        parsed_salary=parse_salary(salary_text),
        search_keyword=keyword or entry.get("keyword", ""),
        location=clean_text(entry.get("location", "")),
    )


def raw_job_id(job: JobCard) -> str:
    """Strip the ``indeed:`` namespace prefix for URL building."""
    return re.sub(r"^indeed:", "", getattr(job, "job_id", "") or "")


# ============================================================
# Job detail extraction (browser) + enrichment merge
# ============================================================


def _first_visible_text(page: Any, selectors: tuple[str, ...]) -> str:
    """Return the longest visible text across the given selectors."""
    best = ""
    for selector in selectors:
        try:
            nodes = page.locator(selector)
            count = min(nodes.count(), 6)
        except Exception:
            continue
        for index in range(count):
            try:
                node = nodes.nth(index)
                if not node.is_visible():
                    continue
                text = clean_text(node.inner_text(timeout=2_000))
            except Exception:
                continue
            if len(text) > len(best):
                best = text
        if best:
            return best
    return ""


def _page_is_closed(page: Any) -> bool:
    """Whether the page (or its context) is gone."""
    try:
        if hasattr(page, "is_closed") and page.is_closed():
            return True
    except Exception:
        return True
    return False


def _is_closed_error(exc: Exception) -> bool:
    """Whether an exception means the browser/page is gone."""
    text = f"{type(exc).__name__}: {exc}".lower()
    return "targetclosed" in text or "has been closed" in text or "closed" in text and "target" in text


def _body_text(page: Any, limit: int = 20_000) -> str:
    try:
        return (page.locator("body").inner_text(timeout=3_000) or "")[:limit]
    except Exception:
        return ""


def _jsonld_job_posting(page: Any) -> dict[str, Any]:
    """Return the DOM-embedded ``JobPosting`` object, when present.

    Indeed renders a ``application/ld+json`` ``JobPosting`` block on the
    job page. It is read from the live DOM (never invented) and every
    field is optional.
    """
    try:
        raw = page.evaluate(
            """
            () => {
                const out = [];
                for (const s of document.querySelectorAll(
                    "script[type='application/ld+json']"
                )) {
                    try { out.push(JSON.parse(s.textContent || '{}')); }
                    catch (e) { /* ignore malformed blocks */ }
                }
                return out;
            }
            """
        )
    except Exception:
        return {}
    if not isinstance(raw, list):
        return {}

    def _walk(node: Any) -> dict[str, Any] | None:
        if isinstance(node, dict):
            node_type = node.get("@type")
            if node_type == "JobPosting":
                return node
            for value in node.values():
                found = _walk(value)
                if found:
                    return found
        elif isinstance(node, list):
            for item in node:
                found = _walk(item)
                if found:
                    return found
        return None

    for item in raw:
        found = _walk(item)
        if found:
            return found
    return {}


def _jsonld_location(posting: dict[str, Any]) -> str:
    location = posting.get("jobLocation") or {}
    if isinstance(location, list):
        location = location[0] if location else {}
    if not isinstance(location, dict):
        return ""
    address = location.get("address") or {}
    if isinstance(address, list):
        address = address[0] if address else {}
    if not isinstance(address, dict):
        return ""
    parts = [
        address.get("addressLocality"),
        address.get("addressRegion"),
        address.get("addressCountry"),
    ]
    values = [str(part) for part in parts if part]
    return ", ".join(values)[:160]


def _jsonld_salary(posting: dict[str, Any]) -> str:
    base_salary = posting.get("baseSalary") or {}
    if not isinstance(base_salary, dict):
        return ""
    value = base_salary.get("value") or {}
    if not isinstance(value, dict):
        return ""
    currency = str(value.get("currency") or base_salary.get("currency") or "")
    low = value.get("minValue") or value.get("value")
    high = value.get("maxValue")
    if low in (None, "") and high in (None, ""):
        return ""
    unit = str(base_salary.get("unitText") or "").strip()
    if low in (None, ""):
        return clean_text(f"{high} {currency} {unit}")[:120]
    if high in (None, "") or high == low:
        return clean_text(f"{low} {currency} {unit}")[:120]
    return clean_text(f"{low}-{high} {currency} {unit}")[:120]


def _strip_html(text: str) -> str:
    """Turn an HTML fragment (e.g. a JSON-LD description) into plain text."""
    if not text:
        return ""
    without_scripts = re.sub(
        r"(?is)<(script|style)\b.*?</\1>", " ", text
    )
    with_breaks = re.sub(r"(?i)<br\s*/?>", "\n", without_scripts)
    with_breaks = re.sub(r"(?i)</(p|div|li|h[1-6]|tr)>", "\n", with_breaks)
    plain = re.sub(r"(?s)<[^>]+>", " ", with_breaks)
    plain = (
        plain.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
    )
    return re.sub(r"[ \t]+", " ", plain).strip()


def _clean_description(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"[ \t\u00a0]+", " ", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()[:MAX_DESCRIPTION_CHARS]


def extract_indeed_job_detail(
    page: Any,
    *,
    expected_job_id: str = "",
    expected_title: str = "",
) -> dict[str, Any]:
    """Extract the observed fields of one open Indeed job detail page.

    Returns a dict with:

    ``state``            — ``usable`` / ``identity_mismatch`` /
                           ``not_found`` / ``checkpoint`` /
                           ``access_denied`` / ``rate_limited``
    ``job_description``  — full description text ("" when absent)
    ``posted_text``      — posting age ("" when absent)
    ``applicants_text``  — applicant count ("" when absent)
    ``company``          — company ("" when absent)
    ``location``         — location ("" when absent)
    ``salary_text``      — compensation text ("" when absent)
    ``employment_type``  — employment type ("" when absent)

    Nothing is invented: a field that is not observed stays "".
    """
    result: dict[str, Any] = {
        "state": "not_found",
        "reason": "",
        "job_description": "",
        "posted_text": "",
        "applicants_text": "",
        "company": "",
        "location": "",
        "salary_text": "",
        "employment_type": "",
    }

    try:
        current_url = page.url or ""
    except Exception:
        current_url = ""

    body = _body_text(page)
    session = classify_indeed_session(current_url, body)
    if session.is_checkpoint or session.is_access_denied or session.is_rate_limited:
        result["state"] = session.state
        result["reason"] = session.reason
        return result

    posting = _jsonld_job_posting(page)

    description = ""
    if posting.get("description"):
        description = _strip_html(str(posting.get("description")))
    if not description:
        description = _first_visible_text(
            page, JOB_DETAIL_DESCRIPTION_SELECTORS
        )
    result["job_description"] = _clean_description(description)

    company = ""
    if isinstance(posting.get("hiringOrganization"), dict):
        company = clean_text(
            str(posting["hiringOrganization"].get("name") or "")
        )
    if not company:
        company = _first_visible_text(page, JOB_DETAIL_COMPANY_SELECTORS)
    result["company"] = company[:160]

    location = _jsonld_location(posting)
    if not location:
        location = _first_visible_text(page, JOB_DETAIL_LOCATION_SELECTORS)
    result["location"] = location[:160]

    salary_text = ""
    if posting:
        salary_text = _jsonld_salary(posting)
    if not salary_text:
        salary_text = _first_visible_text(page, JOB_DETAIL_SALARY_SELECTORS)
    if not salary_text:
        match = re.search(
            r"(?:₹|\$|Rs\.?|INR)\s?\d[\d,]*(?:\.\d+)?"
            r"(?:\s*-\s*(?:₹|\$|Rs\.?|INR)?\s?\d[\d,]*(?:\.\d+)?)?"
            r"\s*(?:a\s+)?(?:/|per\s+)?"
            r"(?:hour|year|month|day|annum)?",
            body,
            re.I,
        )
        if match:
            salary_text = clean_text(match.group(0))
    result["salary_text"] = salary_text[:120]

    title = ""
    if posting.get("title"):
        title = clean_text(str(posting.get("title")))
    if not title:
        title = _first_visible_text(page, JOB_DETAIL_TITLE_SELECTORS)

    posted = ""
    if posting.get("datePosted"):
        raw_posted = clean_text(str(posting.get("datePosted")))[:60]
        # JSON-LD carries an ISO timestamp; keep the observed date only.
        iso = re.match(r"(\d{4}-\d{2}-\d{2})", raw_posted)
        posted = iso.group(1) if iso else raw_posted
    if not posted and body:
        match = POSTED_AGE_RE.search(body)
        if match:
            posted = clean_text(match.group(0))[:60]
    result["posted_text"] = posted

    if body:
        applicants = re.search(
            r"(\d+[\d,]*\s+(?:applicants?|people have applied|people applied))",
            body,
            re.I,
        )
        if applicants:
            result["applicants_text"] = clean_text(applicants.group(1))[:60]

    if body:
        employment = EMPLOYMENT_TYPE_RE.search(body)
        if employment:
            result["employment_type"] = clean_text(employment.group(1))[:60]

    # ---- identity verification -----------------------------------
    observed_id = job_id_from_href(current_url) or ""
    if not observed_id:
        observed_id = job_id_from_data_jk(
            str(posting.get("identifier") or "") or None
        )
    if expected_job_id and observed_id and observed_id != expected_job_id:
        result["state"] = "identity_mismatch"
        result["reason"] = (
            f"detail page identity {observed_id!r} does not match the "
            f"listing {expected_job_id!r}"
        )
        # A mismatched page contributes nothing: its fields are dropped
        # so an unrelated job can never be merged into the listing.
        result.update(
            {
                "job_description": "",
                "posted_text": "",
                "applicants_text": "",
                "company": "",
                "location": "",
                "salary_text": "",
                "employment_type": "",
            }
        )
        return result
    if not observed_id and expected_title:
        normalized_expected = re.sub(r"\s+", " ", expected_title).strip().lower()
        normalized_observed = re.sub(r"\s+", " ", title).strip().lower()
        if normalized_observed and normalized_observed != normalized_expected:
            result["state"] = "identity_mismatch"
            result["reason"] = (
                "detail page title does not match the listing title"
            )
            result.update(
                {
                    "job_description": "",
                    "posted_text": "",
                    "applicants_text": "",
                    "company": "",
                    "location": "",
                    "salary_text": "",
                    "employment_type": "",
                }
            )
            return result

    if not result["job_description"] and not title:
        result["state"] = "not_found"
        result["reason"] = "no job detail content rendered"
        return result

    result["state"] = "usable"
    return result


def enrich_job_card(
    page: Any,
    job: JobCard,
    *,
    restore_url: str | None = None,
    nav_timeout_ms: int = 30_000,
    route_recorder: Any = None,
) -> JobCard:
    """Open one Indeed listing, extract its detail, and merge what was seen.

    Enrichment is always optional-on-failure: a navigation problem, a
    challenge, an identity mismatch or a missing description leaves the
    card un-enriched instead of raising. Only observed fields are merged;
    an empty observation never overwrites list data.

    ``route_recorder(kind, requested, landed)`` — when given — receives
    the observed navigation, so the route trace stays factual.
    """
    target = job.url or canonical_job_url(raw_job_id(job))
    try:
        page.goto(target, wait_until="commit", timeout=nav_timeout_ms)
    except Exception as exc:
        print(
            f"{TAG} CODE=DETAIL_NAV_FAILED could not open {target}: "
            f"{type(exc).__name__}: {exc}"
        )
        return job

    if route_recorder is not None:
        try:
            landed = page.url or target
        except Exception:
            landed = target
        try:
            route_recorder("detail", target, landed)
        except Exception:
            pass

    try:
        page.wait_for_timeout(1_500)
    except Exception:
        pass

    detail = extract_indeed_job_detail(
        page,
        expected_job_id=raw_job_id(job),
        expected_title=job.title,
    )

    state = detail.get("state")
    if state == "identity_mismatch":
        print(
            f"{TAG} CODE=DETAIL_IDENTITY_MISMATCH {detail.get('reason')}; "
            "card recorded un-enriched."
        )
        return job
    if state in {"checkpoint", "access_denied", "rate_limited"}:
        print(
            f"{TAG} CODE=DETAIL_BLOCKED detail page reported "
            f"{state} ({detail.get('reason')}); card recorded un-enriched."
        )
        return job
    if state != "usable":
        print(
            f"{TAG} CODE=DETAIL_NOT_FOUND {detail.get('reason') or state}; "
            "card recorded un-enriched."
        )
        return job

    # Only observed values are merged; missing information stays missing.
    if detail.get("job_description"):
        job.job_description = detail["job_description"]
        job.enriched = True
    if detail.get("posted_text"):
        job.posted_text = detail["posted_text"]
    if detail.get("applicants_text"):
        job.applicants_text = detail["applicants_text"]
    if not (job.company or "").strip() and detail.get("company"):
        job.company = detail["company"]
    if not (job.location or "").strip() and detail.get("location"):
        job.location = detail["location"]
    if not (job.salary_text or "").strip() and detail.get("salary_text"):
        job.salary_text = detail["salary_text"]
        job.parsed_salary = parse_salary(detail["salary_text"])

    print(
        f"{TAG} enriched job {job.job_id}: "
        f"description_chars={len(job.job_description or '')} "
        f"posted_text={job.posted_text!r} "
        f"applicants_text={job.applicants_text!r} "
        f"employment_type={detail.get('employment_type', '')!r}"
    )

    if restore_url:
        try:
            page.goto(restore_url, wait_until="commit", timeout=nav_timeout_ms)
            try:
                page.wait_for_timeout(800)
            except Exception:
                pass
        except Exception as exc:
            print(
                f"{TAG} CODE=SEARCH_RESTORE_FAILED could not return to "
                f"the results page: {type(exc).__name__}: {exc}"
            )

    return job


# ============================================================
# Apply flow with correct multi-tab page ownership
# ============================================================


class IndeedApplyFlow:
    """Indeed application flow bound to the *active* application page.

    Page-ownership contract (Playwright): a ``Page`` is one tab. A click
    that opens a new tab/popup never retargets the original handle, so
    every step after the Apply click runs against ``self.active_page``,
    which is resolved once via ``expect_popup`` / context-page growth /
    same-tab navigation detection.
    """

    def __init__(self, page: Page, ctx: BoardContext) -> None:
        self.page = page
        self.ctx = ctx
        self.active_page: Any = page
        self.opened_new_page = False
        self.external_url = ""

    # --------------------------------------------------------
    # Result helper
    # --------------------------------------------------------

    def _result(self, status: str, note: str = "") -> ApplyResult:
        try:
            url = self.active_page.url or self.page.url
        except Exception:
            url = ""
        result = ApplyResult(status=status, note=note, application_url=url or "")
        external = (self.external_url or "").strip()
        if external:
            try:
                result.external_url = external  # type: ignore[attr-defined]
            except Exception:
                pass
        return result

    # --------------------------------------------------------
    # Candidate knowledge
    # --------------------------------------------------------

    def _profile_value(self, key: str, default: str = "") -> str:
        value = (self.ctx.profile or {}).get(key)
        if value is None:
            return default
        if isinstance(value, list):
            return ", ".join(str(item) for item in value[:6])
        return str(value)

    def _knowledge_lookup(self, question: str) -> str:
        """Best-effort lookup in config/knowledge.json (never invents)."""
        try:
            knowledge_path = Path(
                (self.ctx.profile or {}).get(
                    "knowledge_path", "config/knowledge.json"
                )
            )
            if not knowledge_path.exists():
                return ""
            data = json.loads(knowledge_path.read_text(encoding="utf-8"))
            facts = data.get("facts", data) if isinstance(data, dict) else []
            if isinstance(facts, dict):
                for key, value in facts.items():
                    if key and key.lower() in (question or "").lower() and value:
                        return str(value)
            return ""
        except Exception:
            return ""

    def _cover_letter(self) -> str:
        headline = self._profile_value("current_role", "Software Engineer")
        skills = self._profile_value("skills", "")
        return (
            "I am applying for this position. I work as a "
            f"{headline} with hands-on experience in "
            f"{skills}. I would be glad to contribute "
            "and learn with your team."
        )

    # --------------------------------------------------------
    # Page state detection (observable evidence only)
    # --------------------------------------------------------

    def _page_text(self, page: Any, limit: int = 8000) -> str:
        try:
            return (page.locator("body").inner_text(timeout=2000) or "")[:limit]
        except Exception:
            return ""


    def _detect_state(self, page: Any) -> str:
        try:
            url = (page.url or "").lower()
        except Exception:
            url = ""

        text = self._page_text(page).lower()

        # Detect session restrictions consistently with the shared classifier.
        session = classify_indeed_session(url, text)
        if session.is_rate_limited:
            return SESSION_RATE_LIMITED
        if session.is_access_denied:
            return SESSION_ACCESS_DENIED
        if session.is_checkpoint:
            return "challenge"
        if session.requires_manual_login or any(
            marker in url for marker in LOGIN_URL_MARKERS
        ):
            return "login_required"

        # Preserve the existing application-state checks.
        if is_success_text(text):
            return "success"
        if is_already_applied_text(text):
            return "already_applied"
        if is_expired_text(text):
            return "expired"

        return "form"

    # --------------------------------------------------------
    # Apply control discovery (never Save/Follow/Share)
    # --------------------------------------------------------

    def _find_button_by_text(self, page: Any, pattern: str) -> Any | None:
        # Legacy selector first (FakePage harness matches exact strings),
        # then broader fallbacks for the live DOM.
        selectors = (
            "button, a[role='button'], input[type='submit']",
            "button, a[role='button'], input[type='submit'], a",
            "button, a",
        )
        candidates: list[Any] = []
        for selector in selectors:
            try:
                buttons = page.locator(selector)
                if buttons.count() > 0:
                    candidates.append(buttons)
                    break
            except Exception:
                continue
        if not candidates:
            return None
        buttons = candidates[0]
        try:
            count = buttons.count()
        except Exception:
            return None
        regex = re.compile(pattern, re.I)
        excluded = re.compile("|".join(APPLY_EXCLUDED_PATTERNS), re.I)
        for index in range(count):
            button = buttons.nth(index)
            try:
                if not button.is_visible():
                    continue
                try:
                    text = button.inner_text(timeout=500) or ""
                except Exception:
                    text = ""
                try:
                    aria = button.get_attribute("aria-label", timeout=500) or ""
                except Exception:
                    aria = ""
                combined = f"{text} {aria}".strip()
                if not combined or excluded.search(combined):
                    continue
                if regex.search(combined):
                    return button
            except Exception:
                continue
        return None

    def _find_apply_control(self, page: Any) -> Any | None:
        for selector in APPLY_BUTTON_SELECTORS:
            try:
                control = page.locator(selector)
                if control.count() > 0 and control.first.is_visible():
                    return control.first
            except Exception:
                continue
        # Semantic role-first lookup, then text fallback.
        for role_name in ("Apply now", "Apply"):
            try:
                locator = page.get_by_role("button", name=role_name)
                if locator.count() > 0 and locator.first.is_visible():
                    return locator.first
            except Exception:
                pass
        return self._find_button_by_text(page, r"apply\s*now|\bapply\b")

    # --------------------------------------------------------
    # Popup / new-tab capture (listener BEFORE click)
    # --------------------------------------------------------

    def _context_pages(self) -> list[Any]:
        try:
            pages = getattr(self.ctx.context, "pages", None)
            if isinstance(pages, list):
                return pages
        except Exception:
            pass
        try:
            inner = getattr(self.page, "context", None)
            if inner is not None and hasattr(inner, "pages"):
                return list(inner.pages)
        except Exception:
            pass
        return []

    def _click_and_capture(self, control: Any) -> tuple[bool, Any, bool]:
        """Click Apply; return (clicked, active_page, opened_new_page).

        Listener is registered before the click so the event cannot be
        missed. Supports real Playwright ``expect_popup`` and the
        FakePage harness (context.pages growth after on_click).
        """
        before = [id(page) for page in self._context_pages()]
        popup_cm = None
        popup_info: Any = None
        if hasattr(self.page, "expect_popup"):
            try:
                popup_cm = self.page.expect_popup(timeout=8000)
                popup_info = popup_cm.__enter__()
            except Exception:
                popup_cm = None
                popup_info = None
        try:
            try:
                control.scroll_into_view_if_needed(timeout=3000)
            except Exception:
                pass
            control.click(timeout=8000)
            print(f"{TAG} apply control clicked.")
        except Exception as exc:
            if popup_cm is not None:
                try:
                    popup_cm.__exit__(type(exc), exc, None)
                except Exception:
                    pass
            print(f"{TAG} apply click failed: {type(exc).__name__}: {exc}")
            return False, self.page, False
        # Fast path: real popup event.
        if popup_cm is not None:
            try:
                new_page = popup_info.value if popup_info is not None else None
            except Exception as exc:
                print(f"{TAG} no popup opened ({type(exc).__name__}); same-tab flow.")
                try:
                    popup_cm.__exit__(None, None, None)
                except Exception:
                    pass
                return True, self.page, False
            try:
                popup_cm.__exit__(None, None, None)
            except Exception:
                pass
            if new_page is not None:
                try:
                    new_page.wait_for_load_state("domcontentloaded", timeout=15000)
                except Exception:
                    pass
                print(f"{TAG} captured popup/new-tab application page.")
                return True, new_page, True
            return True, self.page, False
        # Fallback: context page growth (works with FakeContext too).
        try:
            self.page.wait_for_timeout(1200)
        except Exception:
            pass
        after = self._context_pages()
        fresh = [page for page in after if id(page) not in before]
        if fresh:
            active = fresh[-1]
            try:
                active.wait_for_timeout(800)
            except Exception:
                pass
            print(f"{TAG} captured new-tab application page.")
            return True, active, True
        return True, self.page, False

    # --------------------------------------------------------
    # Field handling on the ACTIVE page
    # --------------------------------------------------------

    def _iter_frames(self, page: Any) -> list[Any]:
        try:
            frames = getattr(page, "frames", None)
            if frames:
                return list(frames)
        except Exception:
            pass
        return [page]

    def _field_context_text(self, page: Any, field: Any) -> str:
        parts: list[str] = []
        for attr in ("placeholder", "aria-label", "name", "id"):
            try:
                value = field.get_attribute(attr, timeout=500)
                if value:
                    parts.append(str(value))
            except Exception:
                continue
        try:
            label_id = field.get_attribute("id", timeout=500)
            if label_id:
                label = page.locator(f"label[for='{label_id}']")
                if label.count() > 0:
                    parts.append(label.first.inner_text(timeout=500))
        except Exception:
            pass
        return " ".join(parts).lower()

    def _value_for_field(self, context: str) -> str | None:
        mapping = (
            (r"email|e-mail", "email"),
            (r"phone|mobile|tel", "phone"),
            (r"linkedin", "linkedin"),
            (r"github", "github"),
            (r"website|portfolio|url|link(?!edin)", "resume_link"),
            (r"first.?name", "first_name"),
            (r"last.?name|surname", "last_name"),
            (r"full.?name|^name$|\bname\b", "name"),
            (r"location|city", "current_city"),
            (r"cover.?(letter|note)|message|summary|about", None),
            (r"company", "current_company"),
            (r"title|role|position", "current_role"),
        )
        for pattern, key in mapping:
            if re.search(pattern, context or ""):
                if key is None:
                    return self._cover_letter()
                value = self._profile_value(key)
                if value:
                    return value
                known = self._knowledge_lookup(context)
                return known or None
        return self._knowledge_lookup(context) or None


    def _fill_visible_fields(self, page: Any) -> tuple[int, list[str]]:
        """Fill supported fields and verify the live DOM before counting success.

        Returns:
            (verified_filled_count, unresolved_required_fields)
        """
        filled = 0
        unresolved: list[str] = []

        selector = (
            "input[type='text'], input[type='email'], input[type='tel'], "
            "input[type='url'], input:not([type]), textarea, select"
        )

        def add_unresolved(label: str) -> None:
            label = (label or "Unidentified required field")[:120]
            if label not in unresolved:
                unresolved.append(label)

        def is_required(field: Any) -> bool:
            try:
                required = field.get_attribute("required", timeout=500)
            except Exception:
                required = None

            try:
                aria_required = field.get_attribute(
                    "aria-required", timeout=500
                )
            except Exception:
                aria_required = None

            return required is not None or str(aria_required).lower() == "true"

        def verify_value(field: Any, tag: str, expected: str) -> bool:
            """Verify actual input state, handling select labels and values."""
            try:
                if tag == "select":
                    selected = field.evaluate(
                        """el => ({
                            value: el.value ?? "",
                            label: el.selectedOptions?.[0]?.textContent?.trim() ?? ""
                        })"""
                    )
                    if not isinstance(selected, dict):
                        return False

                    actual_value = str(selected.get("value", "")).strip()
                    actual_label = str(selected.get("label", "")).strip()

                    return (
                        actual_value == expected.strip()
                        or actual_label == expected.strip()
                    )

                actual = field.input_value(timeout=1000)
                return str(actual or "").strip() == expected.strip()

            except Exception:
                return False

        def control_question(frame: Any, field: Any) -> str:
            """Return the group question where available, not an option label."""
            try:
                question = field.evaluate(
                    r"""el => {
                        const fieldset = el.closest('fieldset');
                        const legend = fieldset?.querySelector('legend');
                        if (legend?.innerText?.trim()) return legend.innerText.trim();

                        const group = el.closest('[role="radiogroup"], [role="group"]');
                        if (group) {
                            const ariaLabel = group.getAttribute('aria-label');
                            if (ariaLabel?.trim()) return ariaLabel.trim();
                            const labelledBy = group.getAttribute('aria-labelledby');
                            if (labelledBy) {
                                const text = labelledBy.split(/\s+/)
                                    .map(id => document.getElementById(id))
                                    .filter(Boolean)
                                    .map(node => node.innerText?.trim() || '')
                                    .filter(Boolean).join(' ');
                                if (text) return text;
                            }
                        }

                        const labelledBy = el.getAttribute('aria-labelledby');
                        if (labelledBy) {
                            const text = labelledBy.split(/\s+/)
                                .map(id => document.getElementById(id))
                                .filter(Boolean)
                                .map(node => node.innerText?.trim() || '')
                                .filter(Boolean).join(' ');
                            if (text) return text;
                        }
                        return '';
                    }"""
                )
                if question and str(question).strip():
                    return str(question).strip().lower()
            except Exception:
                pass

            # Fallback includes label[for=id] and accessible field attributes.
            return self._field_context_text(frame, field) or "unidentified required choice"

        def is_checked(field: Any) -> bool:
            try:
                return bool(field.is_checked())
            except Exception:
                return False


        def report_required_choices(frame: Any) -> None:
            """Resolve required choices only from known answers; verify changes."""
            nonlocal filled

            affirmative = {"yes", "true", "1", "agree", "i agree"}
            negative = {"no", "false", "0", "disagree"}

            def normalize(value: Any) -> str:
                return re.sub(r"\s+", " ", str(value or "").strip().lower())

            def option_labels(field: Any) -> set[str]:
                labels = set()
                for attr in ("value", "aria-label"):
                    try:
                        value = normalize(field.get_attribute(attr, timeout=500))
                        if value:
                            labels.add(value)
                    except Exception:
                        pass

                try:
                    field_id = field.get_attribute("id", timeout=500)
                    if field_id:
                        locator = frame.locator(f"label[for='{field_id}']")
                        if locator.count():
                            labels.add(normalize(locator.first.inner_text(timeout=500)))
                except Exception:
                    pass

                return labels

            try:
                controls = frame.locator("input[type='radio'], input[type='checkbox']")
                count = controls.count()
            except Exception:
                return

            seen_radio_groups: set[str] = set()

            for index in range(count):
                field = controls.nth(index)
                try:
                    if not field.is_visible():
                        continue

                    input_type = normalize(field.get_attribute("type", timeout=500))
                    if input_type not in {"radio", "checkbox"} or not is_required(field):
                        continue

                    question = control_question(frame, field)
                    name = field.get_attribute("name", timeout=500) or ""

                    if input_type == "checkbox":
                        if is_checked(field):
                            continue  # Preserve an existing user selection.

                        answer = normalize(self._value_for_field(question))
                        if answer not in affirmative:
                            add_unresolved(question)
                            continue

                        try:
                            field.check(timeout=3000)
                            if is_checked(field):
                                filled += 1
                                print(f"{TAG} verified required checkbox <- {question[:60]!r}")
                            else:
                                add_unresolved(question)
                        except Exception:
                            add_unresolved(question)
                        continue

                    group_key = f"name:{name}" if name else f"question:{question}"
                    if group_key in seen_radio_groups:
                        continue
                    seen_radio_groups.add(group_key)

                    group = []
                    for other_index in range(count):
                        other = controls.nth(other_index)
                        try:
                            if normalize(other.get_attribute("type", timeout=500)) != "radio":
                                continue
                            other_name = other.get_attribute("name", timeout=500) or ""
                            if (name and other_name == name) or (
                                not name and control_question(frame, other) == question
                            ):
                                group.append(other)
                        except Exception:
                            continue

                    if any(is_checked(option) for option in group):
                        continue  # Never overwrite an existing selection.

                    answer = normalize(self._value_for_field(question))
                    if not answer:
                        add_unresolved(question)
                        continue

                    matches = [
                        option for option in group
                        if answer in option_labels(option)
                    ]

                    # Only select a uniquely matching option.
                    if len(matches) != 1:
                        add_unresolved(question)
                        continue

                    try:
                        matches[0].check(timeout=3000)
                        if is_checked(matches[0]):
                            filled += 1
                            print(f"{TAG} verified required radio <- {question[:60]!r}")
                        else:
                            add_unresolved(question)
                    except Exception:
                        add_unresolved(question)

                except Exception as exc:
                    print(
                        f"{TAG} choice inspection failed at #{index}: "
                        f"{type(exc).__name__}"
                    )

        for frame in self._iter_frames(page):
            report_required_choices(frame)
            try:
                fields = frame.locator(selector)
                count = fields.count()
            except Exception:
                continue

            for index in range(count):
                field = fields.nth(index)

                try:
                    if not field.is_visible():
                        continue

                    try:
                        input_type = (
                            field.get_attribute("type", timeout=500) or ""
                        ).lower()
                    except Exception:
                        input_type = ""

                    if input_type in {
                        "hidden", "file", "checkbox", "radio",
                        "submit", "button", "reset", "image",
                    }:
                        continue

                    try:
                        current = field.input_value(timeout=1000) or ""
                    except Exception:
                        current = ""

                    # Never overwrite a value that is already present.
                    if str(current).strip():
                        continue

                    context = self._field_context_text(frame, field)
                    value = self._value_for_field(context)

                    if not value:
                        if is_required(field):
                            add_unresolved(context or f"field #{index}")
                            print(
                                f"{TAG} unresolved required field: "
                                f"{(context or f'field #{index}')[:100]!r}"
                            )
                        continue

                    try:
                        tag = (
                            field.evaluate("el => el.tagName") or ""
                        ).lower()
                    except Exception:
                        tag = ""

                    try:
                        if tag == "select":
                            try:
                                field.select_option(label=value, timeout=3000)
                            except Exception:
                                field.select_option(value=value, timeout=3000)
                        else:
                            field.fill(value, timeout=3000)
                    except Exception as exc:
                        print(
                            f"{TAG} fill failed for {context[:60]!r}: "
                            f"{type(exc).__name__}"
                        )
                        if is_required(field):
                            add_unresolved(context or f"field #{index}")
                        continue

                    if not verify_value(field, tag, str(value)):
                        print(
                            f"{TAG} verification FAILED for "
                            f"{context[:60]!r}; not counting as filled."
                        )
                        if is_required(field):
                            add_unresolved(context or f"field #{index}")
                        continue

                    filled += 1
                    print(
                        f"{TAG} verified field <- {context[:60]!r}"
                    )

                except Exception as exc:
                    print(
                        f"{TAG} field inspection failed at #{index}: "
                        f"{type(exc).__name__}"
                    )
                    continue

        # Upload only an explicitly configured resume, and verify the filename.
        resume_path = self._profile_value("resume_path")
        if resume_path and os.path.isfile(resume_path):
            expected_name = os.path.basename(resume_path)

            for frame in self._iter_frames(page):
                try:
                    file_inputs = frame.locator("input[type='file']")
                    count = file_inputs.count()
                except Exception:
                    continue

                for index in range(count):
                    file_input = file_inputs.nth(index)

                    try:
                        if not file_input.is_visible():
                            # File inputs can be visually hidden but still usable.
                            # Do not skip solely because they are not visible.
                            pass

                        file_input.set_input_files(
                            resume_path, timeout=5000
                        )

                        selected_names = file_input.evaluate(
                            "el => Array.from(el.files || []).map(f => f.name)"
                        )

                        if expected_name in (selected_names or []):
                            filled += 1
                            print(
                                f"{TAG} verified resume upload: {expected_name}"
                            )
                        else:
                            print(
                                f"{TAG} resume upload not verified: "
                                f"expected {expected_name!r}, "
                                f"observed {selected_names!r}"
                            )

                        # Avoid uploading the same resume to every file input.
                        break

                    except Exception as exc:
                        print(
                            f"{TAG} resume upload skipped: "
                            f"{type(exc).__name__}"
                        )

                else:
                    continue

                break

        return filled, unresolved

    def _validation_errors(self, page: Any) -> list[str]:
        """Return distinct, visible validation messages for the current page."""
        errors: list[str] = []
        seen: set[str] = set()

        for selector in (
            "[role='alert']",
            ".error",
            ".field-error",
            "[aria-invalid='true']",
        ):
            try:
                nodes = page.locator(selector)
                count = min(nodes.count(), 30)
            except Exception:
                continue

            for index in range(count):
                node = nodes.nth(index)

                try:
                    if not node.is_visible():
                        continue

                    message = clean_text(
                        node.inner_text(timeout=500)
                    )

                    # Invalid inputs often have no inner text. Look for a nearby
                    # accessible message only when the node itself has no text.
                    if not message:
                        try:
                            message = clean_text(
                                node.get_attribute("aria-label", timeout=300)
                                or node.get_attribute("title", timeout=300)
                                or ""
                            )
                        except Exception:
                            message = ""

                    if not message:
                        continue

                    message = message[:160]
                    key = message.casefold()

                    if key not in seen:
                        seen.add(key)
                        errors.append(message)

                except Exception:
                    continue

        return errors

    def _final_submit_control(self, page: Any) -> Any | None:
        for pattern in SUBMIT_PATTERNS:
            control = self._find_button_by_text(page, pattern)
            if control is not None:
                return control
        return None

    def _progress_control(self, page: Any) -> Any | None:
        for pattern in PROGRESS_PATTERNS:
            control = self._find_button_by_text(page, pattern)
            if control is not None:
                # Never mistake the final Submit for Continue.
                try:
                    text = (control.inner_text(timeout=500) or "").strip().lower()
                except Exception:
                    text = ""
                if re.fullmatch(r"submit(\s+application)?", text):
                    continue
                return control
        return None

    def _request_human_input(self, job: JobCard, questions: list[str]) -> bool:
        try:
            from apps.applications.services import request_user_answer  # type: ignore
        except Exception:
            return False
        try:
            request_user_answer(
                job_id=raw_job_id(job),
                questions=questions,
            )
            print(f"{TAG} HITL requested for {len(questions)} question(s).")
            return True
        except Exception as exc:
            print(f"{TAG} HITL request failed: {type(exc).__name__}: {exc}")
            return False

    # --------------------------------------------------------
    # Main entry point
    # --------------------------------------------------------

    def run(self, job: JobCard) -> ApplyResult:
        # Submission needs BOTH switches; browser discovery alone is not
        # enough (automated Indeed Apply is separately prohibited).
        assert_indeed_apply_authorized()
        raw_id = raw_job_id(job)
        target_url = job.url or canonical_job_url(raw_id)

        # ---- Open the job page (same-tab reference) ----
        try:
            self.page.goto(target_url, wait_until="commit", timeout=30_000)
            try:
                self.page.wait_for_timeout(1200)
            except Exception:
                pass
        except Exception as exc:
            return self._result(
                "failed", f"Could not open job: {type(exc).__name__}: {exc}"
            )

        state = self._detect_state(self.page)
        if state == "challenge":
            return self._result(
                "blocked",
                "Verification challenge detected; stopped without solving.",
            )
        if state == "login_required":
            return self._result("needs_review", "Login required for this posting.")
        if state == "expired":
            return self._result("unavailable", "Posting expired or unavailable.")
        if state == "success" or state == "already_applied":
            return self._result("applied", "Already applied (page evidence).")

        # ---- Click Apply with popup capture ----
        control = self._find_apply_control(self.page)
        if control is None:
            return self._result("skipped", "No apply control found.")
        clicked, active, opened_new = self._click_and_capture(control)
        if not clicked:
            return self._result("skipped", "Apply control could not be activated.")
        self.active_page = active
        self.opened_new_page = opened_new

        try:
            active.wait_for_timeout(1200)
        except Exception:
            pass

        # Closed / detached new page?
        try:
            if hasattr(active, "is_closed") and active.is_closed():
                return self._result("failed", "Application tab closed unexpectedly.")
            _ = active.url
        except Exception as exc:
            return self._result(
                "failed", f"Application page detached: {type(exc).__name__}: {exc}"
            )

        state = self._detect_state(active)
        if state == "challenge":
            return self._result(
                "blocked",
                "Verification challenge on application page; stopped.",
            )
        if state == "login_required":
            return self._result("needs_review", "Application requires login.")
        if state == "expired":
            return self._result("unavailable", "Posting expired during apply.")
        if state == "success" or state == "already_applied":
            return self._result("applied", "Already applied (page evidence).")

        try:
            active_url = active.url or ""
        except Exception:
            active_url = ""

        # ---- External ATS routing (never Indeed selectors there) ----
        if is_external_application_url(active_url):
            self.external_url = active_url
            provider = detect_application_provider_safe(active_url)
            if provider and provider.lower() != "none":
                print(f"{TAG} external ATS detected: {provider}; routing note kept.")
                return self._result(
                    "external_application",
                    f"Redirected to external provider {provider}: {active_url}",
                )
            return self._result(
                "external_application",
                f"Redirected to external site: {active_url}",
            )

        # ---- Walk the (SmartApply / Indeed) form steps ----
        max_steps = max(1, int(getattr(self.ctx, "max_agent_steps", 15) or 15))
        for step in range(1, max_steps + 1):
            print(f"{TAG} step {step}/{max_steps} url={active_url[:80]}")
            state = self._detect_state(active)
            if state == "success":
                return self._result("applied", "Application submitted (page evidence).")
            if state == "already_applied":
                return self._result("applied", "Already applied (page evidence).")
            if state == "challenge":
                return self._result("blocked", "Verification challenge during form.")
            if state == "expired":
                return self._result("unavailable", "Posting expired during form.")

            filled, unresolved = self._fill_visible_fields(active)

            if filled:
                print(f"{TAG} step {step}: verified {filled} field(s).")

            validation_errors = self._validation_errors(active)

            for error in validation_errors[:8]:
                print(f"{TAG} validation: {error}")

            if validation_errors:
                print(
                    f"{TAG} stopping for human review: "
                    f"{len(validation_errors)} visible validation error(s)."
                )
                return self._result(
                    "needs_review",
                    "Visible validation errors remain: "
                    + "; ".join(validation_errors[:4]),
                )
            submit = self._final_submit_control(active)
            if submit is not None:
                if unresolved:
                    if self._request_human_input(job, unresolved):
                        return self._result(
                            "needs_review",
                            f"Paused for user input: {'; '.join(unresolved[:4])}",
                        )
                    return self._result(
                        "needs_review",
                        f"Unresolved required fields: {'; '.join(unresolved[:4])}",
                    )
                if not self.ctx.auto_submit:
                    print(f"{TAG} final submit found; auto_submit disabled.")
                    return self._result("dry_run", "would submit")
                try:
                    submit.scroll_into_view_if_needed(timeout=3000)
                    submit.click(timeout=8000)
                    print(f"{TAG} submit clicked.")
                except Exception as exc:
                    return self._result(
                        "failed", f"Submit click failed: {type(exc).__name__}: {exc}"
                    )
                try:
                    active.wait_for_timeout(2000)
                except Exception:
                    pass
                if self._detect_state(active) == "success":
                    return self._result("applied", "Application submitted.")
                # Uncertain outcome after a real click: never resubmit
                # blindly, never claim success.
                return self._result(
                    "unknown",
                    "Submit clicked; confirmation not observed. Not resubmitted.",
                )

            progress = self._progress_control(active)
            if progress is not None:
                if unresolved:
                    # Do not advance past required questions we cannot
                    # answer — that only manufactures validation loops.
                    if self._request_human_input(job, unresolved):
                        return self._result(
                            "needs_review",
                            f"Paused for user input: {'; '.join(unresolved[:4])}",
                        )
                    return self._result(
                        "needs_review",
                        f"Unresolved required fields: {'; '.join(unresolved[:4])}",
                    )
                try:
                    progress.scroll_into_view_if_needed(timeout=3000)
                    progress.click(timeout=8000)
                    print(f"{TAG} progress button clicked.")
                except Exception as exc:
                    print(f"{TAG} progress click failed: {type(exc).__name__}: {exc}")
                try:
                    active.wait_for_timeout(1200)
                except Exception:
                    pass
                try:
                    active_url = active.url or active_url
                except Exception:
                    pass
                # A later step opening yet another page (nested popup).
                fresh = [p for p in self._context_pages() if p not in (self.page, active)]
                if fresh:
                    active = fresh[-1]
                    self.active_page = active
                    try:
                        active_url = active.url or active_url
                    except Exception:
                        pass
                    print(f"{TAG} followed nested application page.")
                continue

            if unresolved:
                if self._request_human_input(job, unresolved):
                    return self._result(
                        "needs_review",
                        f"Paused for user input: {'; '.join(unresolved[:4])}",
                    )
                return self._result(
                    "needs_review",
                    f"Unresolved required fields: {'; '.join(unresolved[:4])}",
                )
            try:
                active.wait_for_timeout(800)
            except Exception:
                pass

        return self._result("failed", "max steps reached")



# Backward-compatible alias (older imports / tests).
_GenericApplyFlow = IndeedApplyFlow


# ============================================================
# Board
# ============================================================


@register_board
class IndeedBoard(JobBoard):
    """Indeed adapter: SERP discovery + SmartApply-aware apply flow."""

    name = "indeed"

    #: Cooldown applied to the source when Indeed refuses with a
    #: challenge or a block page. The refusal is NOT an HTTP 429, so
    #: the shared limiter never backs off on its own: without this the
    #: next run repeats the refusal immediately and the refusal
    #: escalates from a challenge to a hard block. The pause is stored
    #: in the limiter's database, so it also applies to the next
    #: invocation of the agent.
    CHALLENGE_COOLDOWN_SECONDS = 1800

    #: How many times the agent may wait for the operator to clear a
    #: challenge by hand (the attached-browser route only).
    OPERATOR_CHALLENGE_MAX_WAITS = 2

    #: Cards rejected by the board's own eligibility gate during the
    #: current run. The board filters before the card is yielded, so the
    #: caller cannot see these rejections in its own counter.
    rejected_count: int = 0

    # --------------------------------------------------------
    # Explicit outcome counters
    # --------------------------------------------------------
    #
    # Every card the board sees ends in exactly one outcome. Before these
    # counters existed, two of those outcomes were *silent* (the
    # within-search duplicate skip and the ``min_salary`` skip), so a run
    # could not be reconciled: "48 cards parsed" could not be explained
    # from the reported counts. The counters make the arithmetic exact:
    #
    #     cards_parsed
    #         == cards_duplicate_in_search
    #          + cards_rejected_remote
    #          + cards_below_min_salary
    #          + cards_accepted
    #
    #     cards_accepted == jobs_yielded + jobs_dropped_budget
    #
    # and (in main.py) the run-level totals add
    # ``jobs_yielded == recorded + duplicates + dropped_by_cap``.

    #: Result pages that rendered at least one card.
    pages_rendered: int = 0

    #: Result pages that rendered no card (empty result set / timeout).
    pages_empty: int = 0

    #: Card elements found in the DOM.
    cards_seen: int = 0

    #: Cards that produced a usable entry (id + title).
    cards_parsed: int = 0

    #: Card elements that produced no usable entry (no title / no id).
    cards_unparsed: int = 0

    #: Cards whose job id was already seen in this search combination.
    cards_duplicate_in_search: int = 0

    #: Cards rejected by the remote-only gate.
    cards_rejected_remote: int = 0

    #: Cards skipped because the stated salary is below the threshold.
    cards_below_min_salary: int = 0

    #: Cards that passed every board gate (candidate jobs).
    cards_accepted: int = 0

    #: Candidate jobs handed to the caller.
    jobs_yielded: int = 0

    #: Candidate jobs dropped because the discovery budget was reached.
    jobs_dropped_budget: int = 0

    #: Every navigation the board performed, in order:
    #: ``{"kind": "home"|"search"|"detail", "requested": ..., "landed": ...}``.
    #: The landing URL is the *observed* one after redirects, so the
    #: route transitions (e.g. the ``in.indeed.com`` country redirect and
    #: Indeed's ``vjk`` visitor token) are documented, not assumed.
    route_transitions: list[dict[str, str]] = []

    def record_route(self, kind: str, requested: str, landed: str = "") -> None:
        """Append one observed navigation to the route trace."""
        self.route_transitions.append(
            {
                "kind": kind,
                "requested": requested,
                "landed": landed or requested,
            }
        )
        print(
            f"{TAG} ROUTE {kind}: {requested} -> {landed or requested}"
        )

    def route_trace(self) -> list[dict[str, str]]:
        """Return the observed route transitions."""
        return list(self.route_transitions)

    def outcome_counters(self) -> dict[str, int]:
        """Return the per-run card outcome counters."""
        return {
            "pages_rendered": self.pages_rendered,
            "pages_empty": self.pages_empty,
            "cards_seen": self.cards_seen,
            "cards_parsed": self.cards_parsed,
            "cards_unparsed": self.cards_unparsed,
            "cards_duplicate_in_search": self.cards_duplicate_in_search,
            "cards_rejected_remote": self.cards_rejected_remote,
            "cards_below_min_salary": self.cards_below_min_salary,
            "cards_accepted": self.cards_accepted,
            "jobs_yielded": self.jobs_yielded,
            "jobs_dropped_budget": self.jobs_dropped_budget,
        }

    # --------------------------------------------------------
    # Page management
    # --------------------------------------------------------

    def _ensure_page(self) -> Page:
        if self.page is None:
            # Reuse the shared context page when one exists so callers
            # observe navigation on the page they injected (matches the
            # Glassdoor contract and keeps tests hermetic).
            try:
                pages = getattr(self.ctx.context, "pages", [])
                if pages:
                    self.page = pages[0]
                    return self.page
            except Exception:
                pass
            self.page = self.ctx.context.new_page()
        return self.page

    # --------------------------------------------------------
    # Login
    # --------------------------------------------------------

    def _login_markers_present(self, page: Page) -> bool:
        """Whether the page is an Indeed sign-in page.

        Kept as a small, side-effect-free probe (used by tests and
        diagnostics). It is deliberately NOT used to decide whether
        credentials should be typed: this adapter never types them.
        """
        try:
            url = (page.url or "").lower()
        except Exception:
            return True
        if any(marker in url for marker in LOGIN_URL_MARKERS):
            return True
        try:
            if page.locator("form[action*='login']").count() > 0:
                return True
        except Exception:
            pass
        return False

    def login(self) -> Page:
        """Prepare the Indeed page for discovery.

        Credentials are NEVER typed by this adapter. When the session is
        not signed in, the browser stays visible and the operator signs
        in manually (``main.py --browser-login``); public result cards
        are still readable signed out, so discovery is not blocked by a
        missing session — it is only *reported*.
        """
        assert_live_indeed_access_authorized()
        page = self._ensure_page()
        print(f"{TAG} checking session state...")
        try:
            page.goto(HOME_URL, wait_until="commit", timeout=30_000)
            page.wait_for_timeout(2000)
        except Exception as exc:
            print(f"{TAG} goto warning: {type(exc).__name__}: {exc}")

        try:
            current_url = page.url or ""
        except Exception:
            current_url = ""
        self.record_route("home", HOME_URL, current_url)
        body = _body_text(page)
        session = classify_indeed_session(current_url, body)

        if session.is_rate_limited:
            print(f"{TAG} CODE=RATE_LIMITED {session.reason}")
            return page
        if session.is_checkpoint or session.is_access_denied:
            print(f"{TAG} CODE=ACCESS_BLOCKED {session.reason}")
            return page
        if session.requires_manual_login:
            print(
                f"{TAG} session is not signed in ({session.reason}). "
                "Credentials are never typed by this adapter: sign in "
                "manually with 'python main.py --browser-login'. Public "
                "result cards remain readable signed out."
            )
            return page
        if any(marker in body.lower() for marker in SIGNOUT_MARKERS):
            print(
                f"{TAG} session is signed out (Indeed shows its "
                "'create an account or sign in' prompt). Credentials are "
                "never typed by this adapter: sign in manually with "
                "'python main.py --browser-login'. Public result cards "
                "remain readable signed out."
            )
            return page
        print(f"{TAG} session usable (no sign-in wall detected).")
        return page

    # --------------------------------------------------------
    # Pure extraction helpers (also used by live DOM parsing)
    # --------------------------------------------------------

    def _job_id_from_href(self, href: str) -> str | None:
        return job_id_from_href(href)

    def _extract_cards(self, page: Page) -> list[dict[str, str]]:
        result: list[dict[str, str]] = []
        dom_count = 0
        parsed_count = 0
        for card_selector in CARD_SELECTORS:
            try:
                cards = page.locator(card_selector)
                count = cards.count()
            except Exception:
                continue
            if count == 0:
                continue
            parsed_here: list[dict[str, str]] = []
            for index in range(count):
                entry = self._parse_card(cards.nth(index))
                if entry is not None:
                    parsed_here.append(entry)
            if parsed_here:
                result.extend(parsed_here)
                dom_count = count
                parsed_count = len(parsed_here)
                break
            # The selector matched DOM cards but none of them parsed:
            # keep the numbers so the card accounting stays exact.
            dom_count = count
            parsed_count = 0
        # Card accounting: every DOM card is either parsed or explicitly
        # counted as unparseable. Nothing disappears silently.
        self.cards_seen += dom_count
        self.cards_unparsed += max(dom_count - parsed_count, 0)
        self.cards_parsed += parsed_count
        return result

    def _parse_card(self, card: Any) -> dict[str, str] | None:
        try:
            href = ""
            data_jk: str | None = None
            title = ""
            found = False
            for selector in (LINK_SELECTOR,) + LINK_SELECTORS:
                try:
                    link = card.locator(selector)
                    if link.count() == 0:
                        continue
                    anchor = link.first
                    href = anchor.get_attribute("href", timeout=500) or href
                    candidate = anchor.get_attribute("data-jk", timeout=500)
                    if candidate:
                        data_jk = candidate
                    text = re.sub(
                        r"\s+", " ", anchor.inner_text(timeout=500) or ""
                    ).strip()
                    if text:
                        title = text
                        found = True
                        break
                except Exception:
                    continue
            if not found:
                return None
            job_id = extract_job_id(href, data_jk)
            if not job_id:
                return None
            title = strip_new_badge(title)
            if not title:
                return None

            company = ""
            for company_selector in COMPANY_SELECTORS:
                try:
                    node = card.locator(company_selector)
                    if node.count() > 0:
                        company = clean_text(node.first.inner_text(timeout=500))
                        if company:
                            break
                except Exception:
                    continue

            location = ""
            for location_selector in LOCATION_SELECTORS:
                try:
                    node = card.locator(location_selector)
                    if node.count() > 0:
                        location = clean_text(node.first.inner_text(timeout=500))
                        if location:
                            break
                except Exception:
                    continue

            salary_text = ""
            for salary_selector in (
                "[data-testid='attribute_snippet_testid salary-snippet-container']",
                "li[data-testid*='salary']",
                ".salary-snippet-container",
                ".salaryText",
            ):
                try:
                    node = card.locator(salary_selector)
                    if node.count() > 0:
                        salary_text = clean_text(node.first.inner_text(timeout=500))
                        if salary_text:
                            break
                except Exception:
                    continue

            return {
                "job_id": job_id,
                "title": title,
                "company": company,
                "salary": salary_text,
                "location": location,
                "href": href,
            }
        except Exception:
            return None

    # --------------------------------------------------------
    # Navigation with condition-based waits
    # --------------------------------------------------------

    def _build_search_url(self, keyword: str, location: str, page_number: int) -> str:
        return build_search_url(keyword, location, page_number)

    def _wait_for_results(self, page: Page, timeout_ms: int = 12_000) -> bool:
        """Wait for result containers; distinguish empty vs. failure."""
        deadline = time.monotonic() + timeout_ms / 1000
        while time.monotonic() < deadline:
            if _page_is_closed(page):
                raise IndeedBrowserClosed(
                    "the browser page was closed during the Indeed run"
                )
            try:
                for selector in CARD_SELECTORS:
                    if page.locator(selector).count() > 0:
                        return True
                # Genuine empty state (not a load failure).
                try:
                    empty = page.locator(
                        "text=/no jobs found|no matching jobs|did not match/i"
                    )
                    if empty.count() > 0 and empty.first.is_visible():
                        print(f"{TAG} empty result set confirmed.")
                        return False
                except Exception:
                    pass
            except Exception:
                pass
            # Cheap fast-fail: an interstitial/challenge page never
            # renders cards and announces itself in the title.
            if self._title_is_restriction(page):
                print(
                    f"{TAG} CODE=SEARCH_INTERSTITIAL the results page is "
                    "an interstitial/challenge page."
                )
                return False
            try:
                page.wait_for_timeout(300)
            except Exception:
                break
        # One last check before declaring failure.
        try:
            for selector in CARD_SELECTORS:
                if page.locator(selector).count() > 0:
                    return True
        except Exception:
            pass
        print(f"{TAG} CODE=SEARCH_TIMEOUT no result containers appeared.")
        return False

    def _wait_for_operator(self, page: Page) -> bool:
        """Wait for the operator to clear a challenge by hand.

        Only used on the attached route, where the browser window is in
        front of the operator. The agent never interacts with the
        challenge itself; it only waits.
        """
        print(
            f"{TAG} a challenge is showing in your browser window. "
            "Resolve it there, then press ENTER here to continue."
        )
        try:
            input(f"{TAG} press ENTER when the challenge is cleared... ")
        except (EOFError, KeyboardInterrupt):
            print(
                f"{TAG} no interactive input available; the operator "
                "cannot be waited for."
            )
            return False
        try:
            page.wait_for_timeout(1_000)
        except Exception:
            pass
        return True

    @staticmethod
    def _title_is_restriction(page: Page) -> bool:
        try:
            title = (page.title() or "").strip().lower()
        except Exception:
            return False
        return any(marker in title for marker in RESTRICTION_TITLES)

    def _goto_search(
        self,
        page: Page,
        url: str,
        *,
        rate_limiter: Any = None,
    ) -> bool:
        print(f"{TAG} navigating...")
        if rate_limiter is not None:
            rate_limiter.before_request()
        response = None
        try:
            response = page.goto(url, wait_until="commit", timeout=30_000)
        except Exception as exc:
            if _is_closed_error(exc):
                raise IndeedBrowserClosed(
                    "the browser page was closed during the Indeed run"
                ) from exc
            print(f"{TAG} goto warning: {type(exc).__name__}: {exc}")
            try:
                if "indeed.com" not in (page.url or "").lower():
                    return False
            except Exception:
                return False
        if rate_limiter is not None and response is not None:
            try:
                status = getattr(response, "status", None)
                headers = getattr(response, "headers", {}) or {}
                retry_after = next(
                    (
                        value
                        for key, value in headers.items()
                        if str(key).lower() == "retry-after"
                    ),
                    None,
                )
                rate_limiter.record_response(status, retry_after)
            except Exception:
                pass
        try:
            landed = page.url or url
        except Exception:
            landed = url
        self.record_route("search", url, landed)
        return self._wait_for_results(page)

    def _classify_page(self, page: Page, *, has_content: bool = False) -> IndeedSession:
        """Classify the currently rendered Indeed page."""
        try:
            current_url = page.url or ""
        except Exception:
            current_url = ""
        return classify_indeed_session(
            current_url, _body_text(page), has_content=has_content
        )

    @staticmethod
    def _pace(delay_range: list[float]) -> None:
        """Wait a bounded, random pause between two Indeed searches."""
        low = min(delay_range)
        high = max(delay_range)
        pause = low if high <= low else random.uniform(low, high)
        print(f"{TAG} pacing: waiting {pause:.1f}s before the next search.")
        time.sleep(pause)

    def _indeed_overrides(self) -> dict:
        """The per-board ``board_overrides["indeed"]`` values, if any.

        Indeed needs its own cadence: the shared values are tuned for
        the other boards and are far too fast for a site that answers
        with a challenge page. The override is optional — without it the
        board behaves exactly as before.
        """
        return board_config_overrides(self.ctx.search_config, "indeed")

    def _pause_source(self, rate_limiter: Any, session: Any) -> None:
        """Persist a cooldown after Indeed refused the request.

        The refusal is a challenge or a block page, not a 429, so the
        shared limiter does not back off by itself. Recording the pause
        here is what makes "wait for the backoff and re-run" (K17)
        actionable instead of an instruction nobody can follow.
        """
        if rate_limiter is None:
            return
        pause = getattr(rate_limiter, "pause_source", None)
        if not callable(pause):
            return
        try:
            deadline = pause(self.CHALLENGE_COOLDOWN_SECONDS)
        except Exception as exc:  # pragma: no cover - defensive
            print(f"{TAG} could not record the source cooldown: {exc}")
            return
        remaining = ""
        try:
            import time as _time

            remaining = f" ({max(0.0, float(deadline) - _time.time()):.0f}s left)"
        except (TypeError, ValueError):
            pass
        print(
            f"{TAG} source paused for {self.CHALLENGE_COOLDOWN_SECONDS}s"
            f"{remaining} after '{getattr(session, 'state', 'refusal')}'. "
            "The next run will refuse to start until the pause ends."
        )

    def _detail_page(self) -> tuple[Any, bool]:
        """Return a page to open job details in, plus whether it is owned.

        A dedicated tab is used when the context can provide one so the
        results page survives enrichment; otherwise the board's own page
        is used and the caller restores the results URL afterwards.
        """
        try:
            context = self.ctx.context
            if context is not None:
                new_page = context.new_page()
                if new_page is not None:
                    return new_page, False
        except Exception:
            pass
        return self._ensure_page(), True

    # --------------------------------------------------------
    # stream_jobs
    # --------------------------------------------------------

    def stream_jobs(
        self,
        keywords: list[str],
        location: str,
        job_types: list[str] | None = None,
        min_salary: float = 0,
        max_pages_per_keyword: int = 3,
        **kwargs: Any,
    ) -> Iterator[JobCard]:
        # Optional typed filter model integration (backward compatible).
        filters = kwargs.get("filters")
        if filters is not None:
            try:
                if getattr(filters, "keywords", None):
                    keywords = [filters.keywords]
                if getattr(filters, "location", None):
                    location = filters.location
                if getattr(filters, "max_pages", None):
                    max_pages_per_keyword = filters.max_pages
                kwargs["remote_only"] = getattr(filters, "remote_only", kwargs.get("remote_only"))
            except Exception:
                pass
        assert_live_indeed_access_authorized()
        page = self._ensure_page()
        seen: set[str] = set()
        discovered_total = 0
        max_jobs_to_discover = kwargs.get("max_jobs_to_discover")
        remote_only_cfg = kwargs.get(
            "remote_only", self.ctx.search_config.get("remote_only")
        )
        enrich_details = bool(kwargs.get("enrich_details"))
        rate_limiter = kwargs.get("rate_limiter")
        # Politeness: one bounded pause between two Indeed searches.
        # Indeed serves a Cloudflare checkpoint / HTTP 429 under load,
        # so the adapter paces itself instead of hammering the SERP.
        # A per-board override (``search_config["indeed"]``) wins over
        # the shared value, because Indeed needs a slower cadence than
        # the other boards.
        delays = self._indeed_overrides().get(
            "inter_job_delay_s"
        ) or self.ctx.search_config.get("inter_job_delay_s") or [
            3.0,
            6.0,
        ]
        try:
            delay_range = [float(value) for value in delays]
        except (TypeError, ValueError):
            delay_range = [3.0, 6.0]
        if not delay_range:
            delay_range = [3.0, 6.0]

        for keyword in keywords or []:
            print(f"\n{TAG} keyword={keyword!r}")
            consecutive_empty = 0
            operator_waits = 0
            for page_number in range(1, max(1, max_pages_per_keyword) + 1):
                if (
                    isinstance(max_jobs_to_discover, int)
                    and max_jobs_to_discover > 0
                    and discovered_total >= max_jobs_to_discover
                ):
                    print(f"{TAG} discovery budget reached: {discovered_total}")
                    return
                if page_number > 1 or consecutive_empty:
                    self._pace(delay_range)
                search_url = self._build_search_url(keyword, location, page_number)
                try:
                    ok = self._goto_search(
                        page, search_url, rate_limiter=rate_limiter
                    )
                except SourceRateLimited:
                    # Propagate: the whole source is paused, the caller
                    # must stop instead of trying the next combination.
                    raise

                entries = self._extract_cards(page) if ok else []
                session = self._classify_page(
                    page, has_content=bool(entries)
                )
                if session.is_rate_limited:
                    print(f"{TAG} CODE=RATE_LIMITED {session.reason}")
                    raise SourceRateLimited("indeed", 0.0)
                if session.is_checkpoint or session.is_access_denied:
                    # The agent drives the operator's own browser: the
                    # operator resolves the challenge by hand and the
                    # agent waits. The agent never interacts with the
                    # challenge itself (SAFETY_AND_POLICIES #S10).
                    if (
                        self.ctx.operator_attached
                        and operator_waits < self.OPERATOR_CHALLENGE_MAX_WAITS
                        and self._wait_for_operator(page)
                    ):
                        operator_waits += 1
                        entries = self._extract_cards(page)
                        session = self._classify_page(
                            page, has_content=bool(entries)
                        )
                        if not (
                            session.is_checkpoint or session.is_access_denied
                        ):
                            print(
                                f"{TAG} the operator cleared the challenge; "
                                "continuing."
                            )
                            ok = True
                        else:
                            print(f"{TAG} the challenge is still showing.")
                    if session.is_checkpoint or session.is_access_denied:
                        print(
                            f"{TAG} CODE=ACCESS_BLOCKED {session.reason}; "
                            "stopping this source for this run."
                        )
                        self._pause_source(rate_limiter, session)
                        raise IndeedSessionBlocked(
                            f"{session.reason} (no automated bypass is attempted)",
                            state=session.state,
                            retryable=False,
                        )
                if session.requires_manual_login:
                    print(
                        f"{TAG} CODE=LOGIN_WALL {session.reason}; stopping "
                        "this source for this run."
                    )
                    raise IndeedSessionBlocked(
                        session.reason,
                        state=session.state,
                        retryable=False,
                    )

                if not ok or not entries:
                    self.pages_empty += 1
                    consecutive_empty += 1
                    if consecutive_empty >= 2:
                        break
                    continue

                self.pages_rendered += 1

                new_jobs: list[JobCard] = []
                for entry in entries:
                    namespaced = entry["job_id"]
                    if namespaced in seen:
                        # The same listing was already offered by this
                        # search combination. Counted explicitly so the
                        # card arithmetic adds up.
                        self.cards_duplicate_in_search += 1
                        continue
                    seen.add(namespaced)
                    salary_text = entry.get("salary", "")
                    job = JobCard(
                        job_id=namespaced,
                        title=entry["title"][:200],
                        company=entry.get("company", "")[:160],
                        url=normalize_job_url(
                            entry.get("href", ""), entry["job_id"]
                        ),
                        salary_text=salary_text,
                        parsed_salary=parse_salary(salary_text),
                        search_keyword=keyword,
                        location=entry.get("location", ""),
                    )
                    try:
                        check_job_remote(
                            title=job.title,
                            location=job.location,
                            source="indeed",
                            enabled=remote_only_cfg,
                        )
                    except Exception as rejection:
                        print(f"{TAG} rejected: {rejection}")
                        self.rejected_count += 1
                        self.cards_rejected_remote += 1
                        continue
                    if (
                        min_salary
                        and job.parsed_salary is not None
                        and job.parsed_salary < min_salary
                    ):
                        # Previously silent: now counted and reported.
                        self.cards_below_min_salary += 1
                        continue
                    new_jobs.append(job)

                self.cards_accepted += len(new_jobs)

                print(
                    f"{TAG} {keyword} page {page_number}: "
                    f"{len(new_jobs)} new job(s) ({len(entries)} cards)"
                )
                for index, job in enumerate(new_jobs):
                    if (
                        isinstance(max_jobs_to_discover, int)
                        and max_jobs_to_discover > 0
                        and discovered_total >= max_jobs_to_discover
                    ):
                        self.jobs_dropped_budget += len(new_jobs) - index
                        print(f"{TAG} discovery budget reached: {discovered_total}")
                        return
                    if enrich_details:
                        job = self._enrich(job, search_url)
                    discovered_total += 1
                    self.jobs_yielded += 1
                    print(f"{TAG} job {job.title[:80]} | id={job.job_id}")
                    yield job

    def _enrich(self, job: JobCard, restore_url: str) -> JobCard:
        """Open one listing's detail page and merge the observed fields."""
        detail_page, owned = self._detail_page()
        try:
            return enrich_job_card(
                detail_page,
                job,
                restore_url=restore_url if owned else None,
                route_recorder=self.record_route,
            )
        finally:
            if owned:
                try:
                    detail_page.close()
                except Exception:
                    pass

    # --------------------------------------------------------
    # apply_to_job
    # --------------------------------------------------------

    def apply_to_job(self, job: JobCard) -> ApplyResult:
        # Never reachable from --discover-only; blocked unless the
        # operator explicitly opted into automated submission as well.
        assert_indeed_apply_authorized()
        page = self._ensure_page()
        print(f"{TAG} applying to {job.title[:80]} | id={job.job_id}")
        flow = IndeedApplyFlow(page=page, ctx=self.ctx)
        result = flow.run(job)
        # Keep board.page pointed at the listing page for the next job;
        # the application tab (if any) stays alive in the context for
        # recovery rather than being leaked or closed prematurely.
        return result
