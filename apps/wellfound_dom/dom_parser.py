"""BeautifulSoup-only listing/detail parser for Wellfound (no browser needed)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

BASE_URL = "https://wellfound.com"

_JOB_HREF_RE = re.compile(r"/jobs/([^/?#]+)")
_NON_JOB_PREFIXES = (
    "/jobs",
    "/jobs/",
    "/jobs/home",
    "/jobs/applications",
    "/jobs/messages",
    "/jobs/starred",
    "/jobs/hidden",
)


@dataclass
class RawListing:
    job_id: str
    title: str
    company: str = ""
    url: str = ""
    location: str = ""
    salary_text: str = ""
    description_snippet: str = ""


@dataclass
class DetailData:
    job_id: str
    title: str = ""
    company: str = ""
    description: str = ""
    location: str = ""
    questions: list[dict] = field(default_factory=list)
    linkedin_urls: list[str] = field(default_factory=list)


def _job_id_from_href(href: str) -> str | None:
    if not href:
        return None
    raw = href.split("?")[0].split("#")[0].rstrip("/")
    if raw in _NON_JOB_PREFIXES:
        return None
    match = _JOB_HREF_RE.search(raw)
    if not match:
        return None
    job_id = match.group(1).strip()
    return job_id or None


def _normalize_url(href: str, base_url: str = BASE_URL) -> str:
    absolute = urljoin(base_url.rstrip("/") + "/", href)
    parts = urlsplit(absolute)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/") or "/", "", ""))


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _listing_title(anchor) -> str:
    for selector in ("span[class*='styles_title']", "h2", "h3", "strong"):
        el = anchor.select_one(selector)
        if el and _clean(el.get_text()):
            return _clean(el.get_text())[:200]
    return _clean(anchor.get_text())[:200]


def _listing_company(anchor) -> str:
    # Company lives in the ancestor StartupResult header, not the job anchor.
    parent = anchor
    for _ in range(12):
        parent = getattr(parent, "parent", None)
        if parent is None or not getattr(parent, "get", None):
            break
        testid = ""
        try:
            testid = parent.get("data-test", "") or ""
        except Exception:
            testid = ""
        classes = " ".join(parent.get("class", []) or [])
        if testid == "StartupResult" or "StartupResult" in classes:
            h2 = parent.select_one("h2")
            if h2 and _clean(h2.get_text()):
                return _clean(h2.get_text())[:160]
            break
    return ""


def _leaf_location_texts(anchor) -> list[str]:
    """Return location tags from the innermost location spans only.

    Wellfound nests location spans (``Remote only`` inside a details
    container that itself repeats ``Remote only • Everywhere``), so
    joining every matched span duplicates tokens. Keeping leaves and
    de-duplicating yields "Remote only • Everywhere".
    """
    try:
        spans = anchor.select("span[class*='styles_location']")
    except Exception:
        return []
    leaves: list[str] = []
    for span in spans:
        try:
            if span.select("span[class*='styles_location']"):
                continue  # container span, not a leaf
        except Exception:
            continue
        text = _clean(span.get_text(separator=" "))
        if not text:
            continue
        leaves.append(text[:120])
    unique: list[str] = []
    for text in leaves:
        if text not in unique:
            unique.append(text)
    return unique


def _listing_meta(anchor) -> tuple[str, str]:
    location, salary = "", ""
    leaves = _leaf_location_texts(anchor)
    if leaves:
        location = " • ".join(leaves)[:200]
    comp = anchor.select_one("span[class*='styles_compensation']")
    if comp:
        salary = _clean(comp.get_text())[:120]
    return location, salary


def _is_hidden(element) -> bool:
    """True when the element (or an ancestor) is visually hidden."""
    node = element
    for _ in range(8):
        if node is None or not hasattr(node, "attrs"):
            return False
        try:
            attrs = node.attrs or {}
        except Exception:
            return False
        style = str(attrs.get("style", "") or "").lower()
        if "display:none" in style.replace(" ", "") or "visibility:hidden" in style.replace(
            " ", ""
        ):
            return True
        if attrs.get("hidden") is not None or attrs.get("aria-hidden") == "true":
            return True
        node = getattr(node, "parent", None)
    return False


def parse_listing_html(html: str, base_url: str = BASE_URL) -> list[RawListing]:
    """Extract job listings from a Wellfound search-results page.

    Tolerant of malformed HTML: never raises on bad input, returns [].
    Dedupes relative/absolute/query-variant links to the same job.
    """
    if not html or not isinstance(html, str):
        return []
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        return []
    seen: set[str] = set()
    listings: list[RawListing] = []
    try:
        anchors = soup.find_all("a", href=True)
    except Exception:
        return []
    for anchor in anchors:
        try:
            href = anchor.get("href", "") or ""
        except Exception:
            continue
        if "/jobs/" not in href:
            continue
        if _is_hidden(anchor):
            continue  # hidden/aria-hidden cards are never listings
        job_id = _job_id_from_href(href)
        if not job_id:
            continue
        url = _normalize_url(href, base_url)
        if url in seen:
            continue
        title = _listing_title(anchor)
        if not title:
            continue  # missing title -> unusable card, skip
        company = _listing_company(anchor)
        location, salary = _listing_meta(anchor)
        snippet = _clean(anchor.get_text())[:500]
        seen.add(url)
        listings.append(
            RawListing(
                job_id=job_id,
                title=title,
                company=company,
                url=url,
                location=location,
                salary_text=salary,
                description_snippet=snippet,
            )
        )
    return listings


def parse_listing_file(path: str | Path, base_url: str = BASE_URL) -> list[RawListing]:
    try:
        html = Path(path).read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return []
    except Exception:
        return []
    return parse_listing_html(html, base_url=base_url)


_LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/[^\s\"'<>]+", re.I)


def _detail_questions(soup: BeautifulSoup) -> list[dict]:
    questions: list[dict] = []
    # Heuristic: labels paired with inputs/textareas/selects.
    for label in soup.find_all("label"):
        text = _clean(label.get_text())
        if not text or len(text) < 3:
            continue
        target = label.get("for", "") or ""
        required = False
        max_chars: int | None = None
        control = None
        if target:
            try:
                control = soup.find(id=target)
            except Exception:
                control = None
        if control is None:
            control = label.find_next(["input", "textarea", "select"])
        if control is not None:
            try:
                required = bool(control.get("required") is not None or control.get("aria-required") == "true")
                ml = control.get("maxlength") or control.get("maxLength")
                max_chars = int(ml) if ml else None
            except Exception:
                pass
        questions.append(
            {
                "id": target or f"q_{len(questions)}",
                "prompt": text[:500],
                "required": required,
                "max_chars": max_chars,
            }
        )
    # Bare textareas/inputs with placeholder/name but no label.
    for ctrl in soup.find_all(["textarea", "input", "select"]):
        try:
            ctype = (ctrl.get("type") or "").lower()
        except Exception:
            ctype = ""
        if ctype in {"hidden", "submit", "button", "checkbox", "radio", "file"}:
            continue
        label = _clean(ctrl.get("placeholder", "") or ctrl.get("name", "") or ctrl.get("aria-label", "") or "")
        if not label or any(q["prompt"] == label for q in questions):
            continue
        if ctrl.name == "input" and not label:
            continue
        try:
            ml = ctrl.get("maxlength")
            max_chars = int(ml) if ml else None
        except Exception:
            max_chars = None
        questions.append(
            {"id": _clean(ctrl.get("name", "") or f"q_{len(questions)}"), "prompt": label[:500], "required": False, "max_chars": max_chars}
        )
    return questions


def _next_data_job_id(html: str) -> str:
    """Recover the current page's job id from Next.js ``__NEXT_DATA__``.

    Wellfound embeds ``params.jobId`` in the bootstrap payload, which is
    the authoritative id for the detail page being viewed (the ``/jobs/``
    anchors on the page belong to *similar* jobs, not this one).
    """
    try:
        raw = html or ""
        match = re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', raw, re.S)
        if not match:
            return ""
        data = json.loads(match.group(1))
        params = (((data.get("props") or {}).get("pageProps") or {}).get("params")) or {}
        job_id = params.get("jobId") or params.get("job_id") or ""
        return str(job_id).strip()
    except Exception:
        return ""


def parse_detail_html(html: str, url: str = "", base_url: str = BASE_URL) -> DetailData:
    job_id = _job_id_from_href(url or "") or ""
    if not job_id:
        job_id = _next_data_job_id(html or "")
    if not html or not isinstance(html, str):
        return DetailData(job_id=job_id)
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        return DetailData(job_id=job_id)
    try:
        text = soup.get_text(separator="\n")
    except Exception:
        text = ""
    h1 = soup.find("h1")
    title = _clean(h1.get_text()) if h1 else ""
    if not title:
        title_tag = soup.find("title")
        title = _clean(title_tag.get_text()).split("|")[0].strip()[:200] if title_tag else ""
    # Description: longest plausible content block, fallback to body text.
    description = ""
    candidates = []
    for selector in ("article", "main", "[class*='description']", "[class*='Description']", "[class*='about']", "[class*='About']"):
        try:
            for el in soup.select(selector):
                t = _clean(el.get_text(separator=" "))
                if len(t) > 200:
                    candidates.append(t)
        except Exception:
            continue
    if candidates:
        description = max(candidates, key=len)[:20000]
    else:
        description = _clean(text)[:20000]
    company = ""
    try:
        anchor = soup.find("a", href=re.compile(r"/company/"))
        if anchor:
            company = _clean(anchor.get_text())[:160]
    except Exception:
        pass
    if not company and title:
        # "Founding Backend Engineer at Kalmus" -> Kalmus
        match = re.search(r"\bat\s+([A-Z][\w&.'-]*(?:\s+[A-Z][\w&.'-]*)*)", title)
        if match:
            company = _clean(match.group(1))[:160]
    if not company:
        og = soup.find("meta", attrs={"property": "og:title"})
        if og and og.get("content"):
            company = _clean(og.get("content")).split("|")[0].strip()[:160]
    questions = _detail_questions(soup)
    linkedin_urls = sorted(set(_LINKEDIN_RE.findall(html or "")))
    return DetailData(
        job_id=job_id or _job_id_from_href(url or "") or "",
        title=title[:200],
        company=company,
        description=description,
        location="",
        questions=questions,
        linkedin_urls=linkedin_urls,
    )


def parse_detail_file(path: str | Path, url: str = "") -> DetailData:
    try:
        html = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return DetailData(job_id=_job_id_from_href(url or "") or "")
    return parse_detail_html(html, url=url)
