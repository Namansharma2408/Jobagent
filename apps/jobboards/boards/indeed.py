"""Indeed board adapter.

Verified against the repository fixture ``indeed.html`` (repo root):

- Page type: Indeed India SERP (search results), title
  "1,167,000 Job Vacancies in India | Indeed".
- 16 ``div.job_seen_beacon`` cards. Each card carries its title in
  ``h3.jobTitle a.jcs-JobTitle`` (NOT ``h2``), the stable id in the
  ``data-jk`` attribute, and company/location in
  ``span[data-testid='company-name']`` /
  ``div[data-testid='text-location']``.
- Organic cards link to ``/rc/clk?jk=<id>`` or ``/viewjob?jk=<id>``;
  sponsored cards link to ``/pagead/clk?...`` with NO ``jk`` query
  param — ``data-jk`` is the only reliable id there. The old
  ``h2.jobTitle a[href*='/viewjob?jk=']`` selector therefore matched
  zero cards; this module prefers ``data-jk`` and falls back to the
  ``jk`` query param.
- The right-hand detail pane exposes an "Apply now" anchor pointing at
  ``https://smartapply.indeed.com/...`` — i.e. Apply typically leaves
  the SERP (new tab / popup / same-tab navigation to SmartApply or an
  external ATS). The apply flow below captures the new page and routes
  every subsequent action to the *active* application page.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import quote, urlencode, urlparse

from playwright.sync_api import Page

from apps.authagent.auth_universal import (
    resolve_credentials,
    universal_login_fallback,
)

from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)

from apps.jobboards.remote_filter import check_job_remote
from apps.jobboards.search import JobCard, parse_salary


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
    "captcha",
    "robot check",
    "verify you are human",
    "unusual traffic",
    "checkpoint",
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
        if any(marker in url for marker in LOGIN_URL_MARKERS):
            return "login_required"
        text = self._page_text(page).lower()
        if is_challenge_text(text, url):
            return "challenge"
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
        """Fill supported fields; return (filled, unresolved_required)."""
        filled = 0
        unresolved: list[str] = []
        selector = (
            "input[type='text'], input[type='email'], input[type='tel'], "
            "input[type='url'], input:not([type]), textarea, select"
        )
        for frame in self._iter_frames(page):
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
                    if input_type in {"hidden", "file", "checkbox", "radio", "submit", "button"}:
                        continue
                    try:
                        current = field.input_value(timeout=1000) or ""
                    except Exception:
                        current = ""
                    if str(current).strip():
                        continue
                    context = self._field_context_text(frame, field)
                    value = self._value_for_field(context)
                    if not value:
                        try:
                            required = field.get_attribute("required", timeout=300)
                        except Exception:
                            required = None
                        try:
                            aria_required = field.get_attribute("aria-required", timeout=300)
                        except Exception:
                            aria_required = None
                        if required is not None or (aria_required or "").lower() == "true":
                            label = context[:80] or f"field #{index}"
                            if label not in unresolved:
                                unresolved.append(label)
                        continue
                    tag = ""
                    try:
                        tag = (field.evaluate("el => el.tagName") or "").lower()
                    except Exception:
                        tag = ""
                    if tag == "select":
                        try:
                            field.select_option(label=value, timeout=3000)
                        except Exception:
                            try:
                                field.select_option(value=value, timeout=3000)
                            except Exception:
                                continue
                    else:
                        field.fill(value, timeout=3000)
                    try:
                        verify = field.input_value(timeout=1000) or ""
                        if verify.strip() != value.strip():
                            pass
                    except Exception:
                        pass
                    filled += 1
                    print(f"{TAG} filled field <- {context[:60]!r}")
                except Exception:
                    continue
        # Native checkboxes/radios with resolvable labels: leave to the
        # shared engine semantics — only check work-authorization style
        # boxes when the profile explicitly consents. Default: untouched.
        resume_path = self._profile_value("resume_path")
        if resume_path and os.path.exists(resume_path):
            try:
                file_input = page.locator("input[type='file']")
                if file_input.count() > 0:
                    file_input.first.set_input_files(resume_path, timeout=5000)
                    filled += 1
                    print(f"{TAG} resume uploaded.")
            except Exception as exc:
                print(f"{TAG} resume upload skipped: {type(exc).__name__}")
        return filled, unresolved

    def _validation_errors(self, page: Any) -> list[str]:
        errors: list[str] = []
        for selector in (
            "[role='alert']",
            ".error",
            ".field-error",
            "[aria-invalid='true']",
        ):
            try:
                nodes = page.locator(selector)
                for index in range(min(nodes.count(), 8)):
                    try:
                        text = clean_text(nodes.nth(index).inner_text(timeout=500))
                        if text:
                            errors.append(text[:160])
                    except Exception:
                        continue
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
                print(f"{TAG} step {step}: filled {filled} field(s).")
            for error in self._validation_errors(active)[:4]:
                print(f"{TAG} validation: {error}")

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
        page = self._ensure_page()
        print(f"{TAG} checking login state...")
        try:
            page.goto(HOME_URL, wait_until="commit", timeout=30_000)
            page.wait_for_timeout(2000)
        except Exception as exc:
            print(f"{TAG} goto warning: {type(exc).__name__}: {exc}")

        if not self._login_markers_present(page):
            print(f"{TAG} already logged in.")
            return page

        print(f"{TAG} login required.")
        try:
            email, password = resolve_credentials("indeed")
        except Exception as exc:
            raise RuntimeError(f"Indeed credentials unavailable: {exc}") from exc

        email_selectors = (
            "#ifl-InputFormField-emailOrPhone",
            "input[type='email']",
        )
        filled_email = False
        for selector in email_selectors:
            try:
                field = page.locator(selector)
                if field.count() > 0:
                    field.first.fill(email, timeout=8000)
                    filled_email = True
                    break
            except Exception:
                continue
        if not filled_email:
            raise RuntimeError("Indeed login failed")

        try:
            filled_password = False
            for selector in (
                "#ifl-InputFormField-password",
                "input[type='password']",
            ):
                field = page.locator(selector)
                if field.count() > 0:
                    field.first.fill(password, timeout=8000)
                    filled_password = True
                    break
            if not filled_password:
                raise RuntimeError("password field not found")
        except Exception as exc:
            print(f"{TAG} password fill failed: {type(exc).__name__}: {exc}")
            raise RuntimeError("Indeed login failed")

        clicked = False
        try:
            button = page.locator("button[type='submit']")
            if button.count() > 0:
                button.first.click(timeout=8000)
                clicked = True
        except Exception:
            pass
        if not clicked:
            try:
                page.keyboard.press("Enter")
            except Exception:
                pass
        try:
            page.wait_for_timeout(3000)
        except Exception:
            pass

        try:
            page.goto(HOME_URL, wait_until="commit", timeout=30_000)
            page.wait_for_timeout(2000)
        except Exception as exc:
            print(f"{TAG} verify goto warning: {type(exc).__name__}: {exc}")

        if self._login_markers_present(page):
            print(f"{TAG} native flow failed; trying universal auth engine...")
            fallback = universal_login_fallback(
                self.ctx.context, page, "indeed", headless=self.ctx.headless
            )
            if not fallback.ok or self._login_markers_present(page):
                raise RuntimeError("Indeed login failed")
        print(f"{TAG} login ok.")
        return page

    # --------------------------------------------------------
    # Pure extraction helpers (also used by live DOM parsing)
    # --------------------------------------------------------

    def _job_id_from_href(self, href: str) -> str | None:
        return job_id_from_href(href)

    def _extract_cards(self, page: Page) -> list[dict[str, str]]:
        result: list[dict[str, str]] = []
        for card_selector in CARD_SELECTORS:
            try:
                cards = page.locator(card_selector)
                count = cards.count()
            except Exception:
                continue
            for index in range(count):
                entry = self._parse_card(cards.nth(index))
                if entry is not None:
                    result.append(entry)
            if result:
                break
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

    def _goto_search(self, page: Page, url: str) -> bool:
        print(f"{TAG} navigating...")
        try:
            page.goto(url, wait_until="commit", timeout=30_000)
        except Exception as exc:
            print(f"{TAG} goto warning: {type(exc).__name__}: {exc}")
            try:
                if "indeed.com" not in (page.url or "").lower():
                    return False
            except Exception:
                return False
        return self._wait_for_results(page)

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
        page = self._ensure_page()
        seen: set[str] = set()
        discovered_total = 0
        max_jobs_to_discover = kwargs.get("max_jobs_to_discover")
        remote_only_cfg = kwargs.get(
            "remote_only", self.ctx.search_config.get("remote_only")
        )

        for keyword in keywords or []:
            print(f"\n{TAG} keyword={keyword!r}")
            consecutive_empty = 0
            for page_number in range(1, max(1, max_pages_per_keyword) + 1):
                if (
                    isinstance(max_jobs_to_discover, int)
                    and max_jobs_to_discover > 0
                    and discovered_total >= max_jobs_to_discover
                ):
                    print(f"{TAG} discovery budget reached: {discovered_total}")
                    return
                search_url = self._build_search_url(keyword, location, page_number)
                ok = self._goto_search(page, search_url)
                if not ok:
                    consecutive_empty += 1
                    if consecutive_empty >= 2:
                        break
                    continue
                consecutive_empty = 0
                entries = self._extract_cards(page)
                if not entries:
                    consecutive_empty += 1
                    if consecutive_empty >= 2:
                        break
                    continue

                new_jobs: list[JobCard] = []
                for entry in entries:
                    namespaced = entry["job_id"]
                    if namespaced in seen:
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
                        continue
                    if (
                        min_salary
                        and job.parsed_salary is not None
                        and job.parsed_salary < min_salary
                    ):
                        continue
                    new_jobs.append(job)

                print(
                    f"{TAG} {keyword} page {page_number}: "
                    f"{len(new_jobs)} new job(s) ({len(entries)} cards)"
                )
                for job in new_jobs:
                    discovered_total += 1
                    print(f"{TAG} job {job.title[:80]} | id={job.job_id}")
                    yield job
                    if (
                        isinstance(max_jobs_to_discover, int)
                        and max_jobs_to_discover > 0
                        and discovered_total >= max_jobs_to_discover
                    ):
                        print(f"{TAG} discovery budget reached: {discovered_total}")
                        return

    # --------------------------------------------------------
    # apply_to_job
    # --------------------------------------------------------

    def apply_to_job(self, job: JobCard) -> ApplyResult:
        page = self._ensure_page()
        print(f"{TAG} applying to {job.title[:80]} | id={job.job_id}")
        flow = IndeedApplyFlow(page=page, ctx=self.ctx)
        result = flow.run(job)
        # Keep board.page pointed at the listing page for the next job;
        # the application tab (if any) stays alive in the context for
        # recovery rather than being leaked or closed prematurely.
        return result
