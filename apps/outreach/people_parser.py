"""Deterministic LinkedIn People-page HTML parser.

LIVE PAGE HTML -> normalized person records -> diagnostics.
No classification/ranking/business rules here: those live in
classification.py / ranking.py.
"""

from __future__ import annotations

import html as _html
import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import urlsplit, urlunsplit

from bs4 import BeautifulSoup

from apps.pacing.linkedin import (
    LinkedInProtectionError,
    assert_linkedin_allowed,
)
from apps.outreach.people_selectors import (
    COMPANY_PEOPLE_PATH_RE,
    EMPLOYEE_PROFILE_INFO_SELECTOR,
    ENTITY_LOCKUP_CAPTION_SELECTOR,
    ENTITY_LOCKUP_IMAGE_SELECTOR,
    ENTITY_LOCKUP_SUBTITLE_SELECTOR,
    ENTITY_LOCKUP_TITLE_SELECTOR,
    IGNORED_ANCESTOR_MARKERS,
    PEOPLE_SEARCH_MARKER,
    PERSON_ARIA_LABEL_PREFIX,
    PROFILE_HREF_FRAGMENT,
)

_PEOPLE_PATH_RE = re.compile(COMPANY_PEOPLE_PATH_RE)
_CP_SLUG_RE = re.compile(r"^/company/([^/]+)")


@dataclass
class EmployeeRecord:
    name: str = ""
    profile_url: str = ""  # canonical
    title: str = ""
    headline: str = ""
    location: str = ""
    company_name: str = ""
    company_context: str = ""
    source: str = ""  # source page url
    extraction_confidence: float = 0.0

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "profile_url": self.profile_url,
            "title": self.title,
            "headline": self.headline,
            "location": self.location,
            "company_name": self.company_name,
            "company_context": self.company_context,
            "source": self.source,
            "extraction_confidence": self.extraction_confidence,
        }


@dataclass
class ParseDiagnostics:
    source_url: str = ""
    url_matches_company_people: bool = False
    markers_found: list[str] = field(default_factory=list)
    person_anchor_count: int = 0
    ignored_anchor_count: int = 0
    card_count: int = 0
    duplicate_count: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    records: list[EmployeeRecord]
    diagnostics: ParseDiagnostics


def normalize_whitespace(text: str) -> str:
    return " ".join((text or "").split())


def normalize_text(text: str) -> str:
    text = _html.unescape(text or "")
    text = unicodedata.normalize("NFKC", text)
    return normalize_whitespace(text)


def canonical_profile_url(url: str) -> str:
    """Canonical identity key for a person: scheme+host+/in/slug/."""
    raw = (url or "").strip()
    if not raw:
        return ""
    if raw.startswith("/"):
        raw = f"https://www.linkedin.com{raw}"
    parts = urlsplit(raw)
    host = (parts.netloc or "").lower()
    if host and host not in {"linkedin.com", "www.linkedin.com"}:
        return ""
    if host == "linkedin.com":
        host = "www.linkedin.com"
    else:
        host = "www.linkedin.com"
    path = parts.path or ""
    m = re.match(r"^(/in/[^/]+)", path)
    if m:
        path = m.group(1) + "/"
    path = path.rstrip("/") + "/" if path else path
    return urlunsplit(("https", host, path, "", ""))


def normalize_company_url(url: str) -> str:
    """Normalize a LinkedIn company, /home, or /people URL to its root."""
    raw = (url or "").strip()
    if not raw:
        raise ValueError("company URL is empty")
    if not re.match(r"^https?://", raw, re.IGNORECASE):
        raw = f"https://{raw.lstrip('/')}"
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if host not in {"linkedin.com", "www.linkedin.com"}:
        raise ValueError(f"not a LinkedIn company URL: {url}")
    match = re.match(r"^/company/([^/]+)(?:/(?:home|people))?/?$", parts.path, re.I)
    if not match:
        # Accept a tab URL with trailing path segments, but discard all tab
        # information after the company slug.
        match = re.match(r"^/company/([^/]+)(?:/.*)?$", parts.path, re.I)
    if not match:
        raise ValueError(f"not a LinkedIn company URL: {url}")
    slug = match.group(1).strip()
    if not slug:
        raise ValueError(f"company URL has no slug: {url}")
    return f"https://www.linkedin.com/company/{slug}/"


def _is_ignored_ancestor(tag) -> bool:
    cur = tag
    depth = 0
    while cur is not None and depth < 12:
        marker = " ".join(
            filter(
                None,
                [
                    cur.get("data-test-id", ""),
                    cur.get("id", ""),
                    " ".join(cur.get("class", []) or []),
                    cur.get("role", ""),
                ],
            )
        ).lower()
        if any(m in marker for m in IGNORED_ANCESTOR_MARKERS):
            return True
        cur = cur.parent
        depth += 1
    return False


_DEGREE_RE = re.compile(r"^·?\s*\d+(st|nd|rd|th)\b")

_ACTION_LABELS = frozenset(
    {
        "message",
        "follow",
        "following",
        "connect",
        "subscribe",
        "pending",
        "more",
    }
)


def _looks_like_people_rollup(text: str) -> bool:
    """Match LinkedIn aggregate links that can contain a profile URL.

    People pages may link to a generated aggregate such as
    ``1 employee working in Engineering`` and append a name in the same
    anchor. These are filters/navigation links, not employee cards.
    """
    return bool(
        re.match(
            r"^\d+\s+employees?\s+(?:who\b|working\b|with\b|in\b)",
            (text or "").strip(),
            re.IGNORECASE,
        )
    )


_JUNK_PERSON_TEXT_RE = re.compile(
    r"^(provides services\b|.*\bfollows this page\b|.*\bfollowers?\b$|people also viewed\b|pages people also viewed\b|show all\b)",
    re.IGNORECASE,
)


def _is_junk_person_text(text: str) -> bool:
    clean = normalize_text(text)
    if not clean:
        return True
    return bool(_JUNK_PERSON_TEXT_RE.match(clean))


def _clean_person_name(text: str) -> str:
    clean = normalize_text(text)
    if not clean or _is_junk_person_text(clean):
        return ""
    # LinkedIn's unauthenticated/private employees are genuine page cards
    # but do not expose a confident person name or URL.
    if clean.lower() in {"linkedin member", "linkedin member.", "associated member"}:
        return ""
    return clean


def _extract_name(anchor) -> str:
    label = normalize_text(anchor.get("aria-label") or "")
    if label.startswith(PERSON_ARIA_LABEL_PREFIX):
        return _clean_person_name(label[len(PERSON_ARIA_LABEL_PREFIX):])
    m = re.match(r"^View\s+(?P<name>.+?)[’']s\s+profile$", label, re.IGNORECASE)
    if m:
        return _clean_person_name(m.group("name"))
    text = normalize_text(anchor.get_text(" ", strip=True))
    if "·" in text:
        first = text.split("·", 1)[0].strip()
        return _clean_person_name(first)
    return _clean_person_name(text)


def _role_segment(headline: str, company_name: str) -> str:
    segments = [part.strip() for part in headline.split("|") if part.strip()]
    if not segments:
        return ""
    brand = re.split(r"[^a-z0-9]+", (company_name or "").lower())[0]
    if brand:
        for segment in segments:
            if re.search(rf"\b{re.escape(brand)}\b", segment, re.IGNORECASE):
                return segment
    return segments[0]


def _parse_card_lines(
    lines: list[str], name: str, company_name: str
) -> tuple[str, str, str]:
    remaining = []
    for line in lines:
        if name and line == name:
            continue
        if _DEGREE_RE.match(line):
            continue
        if line.lower() in _ACTION_LABELS:
            continue
        remaining.append(line)
    headline = remaining[0] if remaining else ""
    # The authenticated People cards observed expose one profile headline,
    # not a separate title field. Keep the complete headline and use only
    # its first segment as role evidence; later segments often mention
    # former employers, side projects, or unrelated founder roles.
    title = _role_segment(headline, company_name)
    location = ""
    for line in remaining[1:]:
        if "," in line or re.search(r"\b(area|greater|metropolitan)\b", line, re.IGNORECASE):
            location = line
            break
    return title, headline, location


def _block_lines(block) -> list[str]:
    text = block.get_text("\n", strip=True)
    return [
        normalize_text(line)
        for line in text.splitlines()
        if normalize_text(line)
    ]


def _employee_profile_info_blocks(soup) -> list:
    return soup.select(EMPLOYEE_PROFILE_INFO_SELECTOR)


def _card_title_box(card):
    return card.select_one(ENTITY_LOCKUP_TITLE_SELECTOR)


def _card_subtitle(card) -> str:
    node = card.select_one(ENTITY_LOCKUP_SUBTITLE_SELECTOR)
    return normalize_text(node.get_text(" ", strip=True)) if node else ""


def _card_location(card, name: str, headline: str) -> str:
    caption = card.select_one(ENTITY_LOCKUP_CAPTION_SELECTOR)
    caption_text = normalize_text(caption.get_text(" ", strip=True)) if caption else ""
    if caption_text and caption_text not in {name, headline}:
        return caption_text
    for line in _block_lines(card):
        if not line or line == name or line == headline:
            continue
        if _DEGREE_RE.match(line) or line.lower() in _ACTION_LABELS:
            continue
        if _is_junk_person_text(line) or _looks_like_people_rollup(line):
            continue
        if "," in line or re.search(r"\b(area|greater|metropolitan)\b", line, re.IGNORECASE):
            return line
    return ""


def _employee_card_anchor_candidates(card):
    title_box = _card_title_box(card)
    title_anchor = (
        title_box.select_one(f'a[href*="{PROFILE_HREF_FRAGMENT}"]')
        if title_box
        else None
    )
    image_anchor = card.select_one(
        ENTITY_LOCKUP_IMAGE_SELECTOR.replace("div", "div", 1)
        + f' a[href*="{PROFILE_HREF_FRAGMENT}"]'
    )
    return title_anchor, image_anchor


def _parse_employee_card(card, *, source_url: str, company_name: str) -> EmployeeRecord | None:
    title_anchor, image_anchor = _employee_card_anchor_candidates(card)
    anchor = title_anchor or image_anchor
    if anchor is None:
        return None
    profile_url = canonical_profile_url(anchor.get("href", ""))
    if not profile_url:
        return None

    title_box = _card_title_box(card)
    raw_name = ""
    if title_anchor is not None:
        raw_name = _extract_name(title_anchor)
    if not raw_name and title_box is not None:
        raw_name = _clean_person_name(title_box.get_text(" ", strip=True))
    if not raw_name and image_anchor is not None:
        img = image_anchor.find("img")
        raw_name = _clean_person_name(img.get("alt", "") if img else "")
    headline = _card_subtitle(card)
    if _is_junk_person_text(headline) or _looks_like_people_rollup(headline):
        headline = ""
    title = _role_segment(headline, company_name) if headline else ""
    location = _card_location(card, raw_name, headline)
    confidence = 0.85 if (raw_name and headline) else (0.5 if (raw_name or headline) else 0.3)
    return EmployeeRecord(
        name=raw_name,
        profile_url=profile_url,
        title=title,
        headline=headline,
        location=location,
        company_name=company_name,
        company_context="LinkedIn company People-page membership",
        source=source_url,
        extraction_confidence=confidence,
    )


def parse_people_html(
    html: str,
    *,
    source_url: str = "",
    company_name: str = "",
) -> ParseResult:
    """Parse People-page HTML into normalized, deduped records."""
    diagnostics = ParseDiagnostics(source_url=source_url)
    diagnostics.url_matches_company_people = bool(
        _PEOPLE_PATH_RE.search(source_url or "")
    )

    soup = BeautifulSoup(html or "", "html.parser")
    # The live page uses generated classes and no stable employee-list
    # data marker. Keep this explicitly empty instead of reporting fixture
    # markers as if they had been observed on the authenticated page.

    anchors = soup.find_all(
        "a",
        href=lambda h: isinstance(h, str)
        and PROFILE_HREF_FRAGMENT in h
        and "/in/" in h,
    )
    diagnostics.person_anchor_count = len(anchors)

    records_by_url: dict[str, EmployeeRecord] = {}
    ignored = 0
    cards = _employee_profile_info_blocks(soup)
    diagnostics.markers_found = (
        ["org-people-profile-card__profile-info"] if cards else []
    )

    if cards:
        selected_anchor_nodes = set()
        for card in cards:
            title_anchor, image_anchor = _employee_card_anchor_candidates(card)
            for node in (title_anchor, image_anchor):
                if node is not None:
                    selected_anchor_nodes.add(id(node))
            try:
                record = _parse_employee_card(
                    card, source_url=source_url, company_name=company_name
                )
            except Exception as exc:  # defensive: keep scanning other cards
                diagnostics.errors.append(f"CARD_PARSE_FAILED: {exc}")
                continue
            if record is None:
                ignored += 1
                continue
            if record.profile_url in records_by_url:
                diagnostics.duplicate_count += 1
                previous = records_by_url[record.profile_url]
                if len(record.headline) > len(previous.headline):
                    previous.name = record.name or previous.name
                    previous.title = record.title or previous.title
                    previous.headline = record.headline or previous.headline
                    previous.location = record.location or previous.location
                    previous.extraction_confidence = record.extraction_confidence
                continue
            records_by_url[record.profile_url] = record
        for anchor in anchors:
            if id(anchor) in selected_anchor_nodes:
                continue
            if _is_ignored_ancestor(anchor) or _is_junk_person_text(
                normalize_text(anchor.get_text(" ", strip=True))
            ):
                ignored += 1
            else:
                # A /in/ anchor that is not in an employee profile card
                # (navigation, follower, recommendation, rollup, modal).
                ignored += 1
        diagnostics.ignored_anchor_count = ignored
        diagnostics.card_count = len(records_by_url)
        return ParseResult(
            records=list(records_by_url.values()),
            diagnostics=diagnostics,
        )

    # Legacy fallback: synthetic fixtures and older/non-artdeco pages.
    for anchor in anchors:
        if _is_ignored_ancestor(anchor):
            ignored += 1
            continue
        url = canonical_profile_url(anchor.get("href", ""))
        if not url or "/in/" not in url:
            ignored += 1
            continue
        name = _extract_name(anchor)
        lines = _block_lines(anchor)
        if _looks_like_people_rollup(" ".join(lines)):
            ignored += 1
            continue
        if _is_junk_person_text(" ".join(lines)) or _is_junk_person_text(name):
            ignored += 1
            continue
        # Legacy/synthetic cards may keep the role and location as siblings
        # of a name-only anchor. Live People cards observed contain the full
        # headline inside the profile anchor itself.
        if len(lines) <= 1 or all(
            line == name or _DEGREE_RE.match(line) for line in lines
        ):
            lines = _block_lines(anchor.parent)
        if _looks_like_people_rollup(" ".join(lines)):
            ignored += 1
            continue
        title, headline, location = _parse_card_lines(lines, name, company_name)
        confidence = 0.75 if (name and title) else (0.5 if name else 0.3)
        if url in records_by_url:
            diagnostics.duplicate_count += 1
            previous = records_by_url[url]
            if len(headline) > len(previous.headline):
                previous.name = name or previous.name
                previous.title = title or previous.title
                previous.headline = headline or previous.headline
                previous.location = location or previous.location
                previous.extraction_confidence = confidence
            continue
        records_by_url[url] = EmployeeRecord(
            name=name,
            profile_url=url,
            title=title,
            headline=headline,
            location=location,
            company_name=company_name,
            company_context="LinkedIn company People-page membership",
            source=source_url,
            extraction_confidence=confidence,
        )

    diagnostics.ignored_anchor_count = ignored
    diagnostics.card_count = len(records_by_url)
    return ParseResult(
        records=list(records_by_url.values()),
        diagnostics=diagnostics,
    )


def validate_people_page(
    html: str,
    *,
    url: str = "",
    expected_company_slug: str = "",
) -> list[str]:
    """Return a list of validation error codes; empty means valid."""
    errors: list[str] = []
    lowered_url = (url or "").lower()

    # 1) auth wall
    if any(marker in lowered_url for marker in ("/login", "/uas/", "authwall")):
        errors.append("AUTHENTICATION_REQUIRED")

    # 2) challenge/captcha/restriction from URL+text
    try:
        assert_linkedin_allowed(url=url, text=BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True))
    except LinkedInProtectionError as exc:
        event = exc.signal.event.value
        if event in ("captcha",):
            errors.append("CAPTCHA_DETECTED")
        elif event in ("account_restriction", "suspicious_activity"):
            errors.append("ACCESS_RESTRICTED")
        else:
            errors.append("AUTHENTICATION_REQUIRED")

    # 3) URL must identify the People section and expected company.
    url_is_people = bool(_PEOPLE_PATH_RE.search(url or ""))
    if not url_is_people:
        errors.append("NOT_A_PEOPLE_PAGE")
    if expected_company_slug:
        actual_slug = company_slug_from_url(url).lower()
        if actual_slug != expected_company_slug.lower():
            errors.append("COMPANY_CONTEXT_MISMATCH")

    # 4) DOM recognized. A recognized People tab may still have zero public
    # profile URLs (employees are private "LinkedIn Member" cards), so require
    # employee-card markers in addition to /in/ anchors.
    soup = BeautifulSoup(html or "", "html.parser")
    lowered_html = (html or "").lower()
    in_anchors = soup.find_all(
        "a", href=lambda h: isinstance(h, str) and "/in/" in h
    )
    non_feed = [
        a
        for a in in_anchors
        if not _is_ignored_ancestor(a)
    ]
    employee_cards = soup.select(EMPLOYEE_PROFILE_INFO_SELECTOR)
    people_markers = any(
        marker in lowered_html
        for marker in ("search employees by title", "associated members", "people you may know")
    )
    if not non_feed and not employee_cards and not people_markers:
        errors.append("PEOPLE_DOM_NOT_RECOGNIZED")

    return errors


def company_slug_from_url(url: str) -> str:
    m = _CP_SLUG_RE.match(urlsplit(url).path)
    return m.group(1) if m else ""
