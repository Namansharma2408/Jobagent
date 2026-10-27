"""Result-card parsing for LinkedIn people-search pages.

The earlier prototype read a profile URL and then took the text of the
*whole* result container, which produced records like::

    "Khushi Sah - 2nd Technical Recruiter @SuccessPact | ... Anant Yadav
     is a mutual connection - 2,758 followers"

and empty headlines.  Both are data-integrity bugs: a mutual connection
is a *different person*, and the headline was never read at all because
the (now retired) class selectors no longer exist.

This module parses the card structurally:

* every card is a container (``[role="listitem"]`` and the historic
  result containers);
* the *name* comes from the anchor inside the card's name paragraph;
* the *headline* is the first paragraph after the name paragraph that is
  not an action label, a snippet (``Current: ...``) or a mutual
  connection note;
* the *location* is the paragraph after the headline;
* nothing is invented: a field that the card does not contain stays
  empty, and the record is marked incomplete.

The parser is pure: HTML in, records out.  It never opens a profile page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit

from bs4 import BeautifulSoup


#: Card containers, most specific first.
CARD_SELECTORS: tuple[str, ...] = (
    '[role="listitem"]',
    "li[data-occludable-job-id]",
    ".reusables-search__result-container",
    ".entity-result",
)

#: Paragraph prefixes that describe the *card*, not the headline.
SNIPPET_PREFIXES: tuple[str, ...] = (
    "current",
    "past",
    "present",
    "previous",
    "experience",
    "education",
    "licenses and certifications",
    "skills",
    "public profile",
    "see who",
)

#: Action labels that are buttons, not titles.
ACTION_LABELS: frozenset[str] = frozenset(
    {
        "connect",
        "follow",
        "following",
        "message",
        "view",
        "view profile",
        "pending",
        "more",
        "see more",
        "saved",
        "save",
        "share",
        "connect with",
    }
)

#: Text that marks the mutual-connection / follower block.
MUTUAL_RE = re.compile(
    r"(mutual connection|followers|connections|people also viewed|"
    r"pages people also viewed|show all|see more)",
    re.IGNORECASE,
)

#: A location is a short text with a comma or a known area wording.
_LOCATION_HINT_RE = re.compile(
    r"(,\s|\barea\b|\bgreater\b|\bmetropolitan\b|\bregion\b|"
    r"\bcity\b|\bstate\b|\bprovince\b|\bcounty\b|\bdistrict\b)",
    re.IGNORECASE,
)

#: The degree marker ("1st", "2nd", "3rd") that follows the name.
_DEGREE_RE = re.compile(r"^\s*[•·]?\s*\d+(?:st|nd|rd|th)\b", re.IGNORECASE)

#: A name is at most five words and contains letters.
_NAME_RE = re.compile(r"^[^\W\d_][\w'\-\.]*(?:\s+[^\W\d_][\w'\-\.]*){0,4}$", re.UNICODE)

#: The placeholder LinkedIn shows instead of a name.
ANONYMOUS_NAMES: frozenset[str] = frozenset(
    {"linkedin member", "associated member", "member"}
)

#: Headline shapes that name the employer.
_AT_COMPANY_RE = re.compile(r"^(?P<role>[^@|]{2,80}?)\s*@\s*(?P<company>[^|]{2,80})$")
_AT_COMPANY_IN_TEXT_RE = re.compile(r"\bat\s+(?P<company>[A-Z][\w&.\- ]{1,60})")


@dataclass
class SearchCandidate:
    """One profile as read from a result card."""

    profile_url: str = ""
    name: str = ""
    headline: str = ""
    location: str = ""
    company: str = ""
    search_query: str = ""
    source: str = ""
    source_url: str = ""
    discovered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    confidence: float = 0.0
    review_status: str = "verified"
    notes: list[str] = field(default_factory=list)

    @property
    def is_complete(self) -> bool:
        return bool(self.name and self.profile_url and self.headline)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "headline": self.headline,
            "location": self.location,
            "profile_url": self.profile_url,
            "company": self.company,
            "search_query": self.search_query,
            "source": self.source,
            "source_url": self.source_url,
            "discovered_at": self.discovered_at.isoformat(),
            "confidence": round(self.confidence, 3),
            "review_status": self.review_status,
            "notes": list(self.notes),
        }


@dataclass
class ParseDiagnostics:
    """What the parser saw."""

    cards: int = 0
    profile_links: int = 0
    records: int = 0
    duplicates: int = 0
    rejected: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "cards": self.cards,
            "profile_links": self.profile_links,
            "records": self.records,
            "duplicates": self.duplicates,
            "rejected": list(self.rejected),
            "errors": list(self.errors),
        }


@dataclass
class ParseResult:
    records: list[SearchCandidate]
    diagnostics: ParseDiagnostics


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------


def canonical_profile_url(raw_url: str) -> str:
    """Canonical identity key of a LinkedIn profile.

    Returns an empty string for anything that is not a ``/in/<slug>``
    profile URL: navigation links, company pages, feed links and
    malformed URLs are rejected instead of being invented into a
    profile.
    """
    raw = (raw_url or "").strip()
    if not raw:
        return ""
    if raw.startswith("/"):
        raw = f"https://www.linkedin.com{raw}"
    try:
        parts = urlsplit(raw)
    except ValueError:
        return ""
    host = (parts.hostname or "").lower()
    if host not in {"linkedin.com", "www.linkedin.com", "uk.linkedin.com", "de.linkedin.com"}:
        return ""
    if parts.scheme not in {"http", "https"}:
        return ""
    segments = [segment for segment in (parts.path or "").split("/") if segment]
    if len(segments) < 2 or segments[0].lower() != "in":
        return ""
    slug = segments[1]
    if not slug:
        return ""
    return urlunsplit(("https", "www.linkedin.com", f"/in/{slug}/", "", ""))


def profile_identifier(profile_url: str) -> str:
    """The public identifier (slug) of a canonical profile URL."""
    if not profile_url:
        return ""
    parts = urlsplit(profile_url)
    segments = [segment for segment in (parts.path or "").split("/") if segment]
    if len(segments) >= 2 and segments[0] == "in":
        return segments[1]
    return ""


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def normalize_text(text: str) -> str:
    return " ".join((text or "").split())


def _is_action_label(text: str) -> bool:
    return normalize_text(text).lower().strip(" •·") in ACTION_LABELS


def _is_snippet(text: str) -> bool:
    cleaned = normalize_text(text).lower()
    if not cleaned:
        return False
    return cleaned.startswith(SNIPPET_PREFIXES)


def _is_mutual_block(text: str) -> bool:
    return bool(MUTUAL_RE.search(text or ""))


def _is_valid_name(text: str) -> bool:
    cleaned = normalize_text(text)
    if not cleaned or len(cleaned) > 80:
        return False
    if "•" in cleaned or "|" in cleaned:
        return False
    if _DEGREE_RE.match(cleaned):
        return False
    if cleaned.lower() in {"linkedin member", "linkedin member.", "associated member"}:
        return False
    return bool(_NAME_RE.match(cleaned))


def _strip_degree(text: str) -> str:
    cleaned = normalize_text(text)
    cleaned = re.sub(r"[•·]\s*\d+(?:st|nd|rd|th)\b.*$", "", cleaned, flags=re.IGNORECASE)
    return normalize_text(cleaned)


def _looks_like_location(text: str) -> bool:
    cleaned = normalize_text(text)
    if not cleaned or len(cleaned) > 80:
        return False
    if "@" in cleaned or "|" in cleaned:
        return False
    if _is_snippet(cleaned) or _is_mutual_block(cleaned):
        return False
    return bool(_LOCATION_HINT_RE.search(cleaned))


def extract_company(headline: str, snippet: str = "") -> str:
    """The employer, when the card states it explicitly.

    A *past* employer is never used: the card snippet ``Past: Recruiter
    at Wayfair`` says nothing about where the person works now.
    """
    text = normalize_text(headline)
    if text:
        match = _AT_COMPANY_RE.match(text)
        if match:
            company = normalize_text(match.group("company"))
            if company:
                return company
    snippet_text = normalize_text(snippet)
    if not snippet_text.lower().startswith("current"):
        snippet_text = ""
    for source in (text, snippet_text):
        if not source:
            continue
        match = _AT_COMPANY_IN_TEXT_RE.search(source)
        if match:
            company = normalize_text(match.group("company"))
            company = re.split(r"\s+\||\s{2,}", company)[0].strip()
            if company and len(company) <= 60:
                return company
    return ""


# ---------------------------------------------------------------------------
# Card parsing
# ---------------------------------------------------------------------------


def _card_containers(soup) -> list:
    containers = []
    for selector in CARD_SELECTORS:
        found = soup.select(selector)
        if found:
            containers = found
            break
    return containers


def _name_anchor(card):
    """The anchor that carries the card's own profile link.

    The card contains several profile links: the card's own profile, the
    profile of a *mutual connection* and the profile of another person
    shown in the "people also viewed" block.  Only the anchor in the
    name paragraph belongs to the card.
    """
    candidates = []
    for anchor in card.select('a[href*="/in/"]'):
        href = anchor.get("href") or ""
        if not canonical_profile_url(href):
            continue
        text = normalize_text(anchor.get_text(" ", strip=True))
        if not text or len(text) > 80:
            continue
        if _is_mutual_block(text):
            continue
        if _is_action_label(text):
            continue
        candidates.append((anchor, text))
    if not candidates:
        return None, ""

    # Prefer an anchor that sits in a paragraph without mutual-connection
    # text; among those, the anchor that carries the name (the shortest
    # text) wins - the card wrapper anchor contains the whole card.
    scored = []
    for anchor, text in candidates:
        paragraph = anchor.find_parent("p")
        paragraph_text = normalize_text(paragraph.get_text(" ", strip=True)) if paragraph else ""
        penalised = 1 if _is_mutual_block(paragraph_text) else 0
        # An anchor without a paragraph ancestor is the card wrapper: it
        # repeats the whole card, not the name.
        without_paragraph = 0 if paragraph is not None else 1
        scored.append((penalised, without_paragraph, len(text), anchor, text))
    scored.sort(key=lambda item: item[:3])
    _, _, _, anchor, text = scored[0]
    name = _strip_degree(text)
    if not _is_valid_name(name):
        return anchor, ""
    return anchor, name


def _paragraphs(card) -> list[tuple[str, str]]:
    """The card's paragraphs as ``(text, kind)`` pairs, in document order.

    ``kind`` is one of ``name``, ``snippet``, ``mutual``, ``action`` or
    ``text``.
    """
    result: list[tuple[str, str]] = []
    for paragraph in card.find_all("p"):
        text = normalize_text(paragraph.get_text(" ", strip=True))
        if not text:
            continue
        if _is_action_label(text):
            result.append((text, "action"))
            continue
        if _is_mutual_block(text):
            result.append((text, "mutual"))
            continue
        if _is_snippet(text):
            result.append((text, "snippet"))
            continue
        result.append((text, "text"))
    return result


def parse_card(
    card,
    *,
    query: str = "",
    source: str = "",
    source_url: str = "",
) -> tuple[SearchCandidate | None, str]:
    """Parse one result card.  Returns ``(candidate, reason)``."""
    anchor, name = _name_anchor(card)
    profile_url = canonical_profile_url(anchor.get("href") if anchor else "") if anchor else ""

    paragraphs = _paragraphs(card)
    headline = ""
    location = ""
    snippet = ""

    name_paragraph = anchor.find_parent("p") if anchor is not None else None
    seen_name_paragraph = False
    text_candidates: list[str] = []
    for text, kind in paragraphs:
        if kind == "snippet":
            snippet = snippet or text
            continue
        if kind in {"mutual", "action"}:
            continue
        if text.lower().strip(" .") in ANONYMOUS_NAMES:
            # The placeholder of an anonymous card is not a headline.
            continue
        if name_paragraph is not None and text == normalize_text(
            name_paragraph.get_text(" ", strip=True)
        ):
            seen_name_paragraph = True
            continue
        if not seen_name_paragraph and name_paragraph is not None:
            # Paragraphs before the name paragraph belong to another block.
            continue
        text_candidates.append(text)

    if text_candidates:
        first = text_candidates[0]
        if _looks_like_location(first) and not any(
            token in first for token in (" at ", " @ ", "|")
        ):
            location = first
        else:
            headline = first
            if len(text_candidates) > 1 and _looks_like_location(text_candidates[1]):
                location = text_candidates[1]

    company = extract_company(headline, snippet)

    if not profile_url and not name and not headline:
        return None, "no_profile_link"
    if not profile_url:
        candidate = SearchCandidate(
            profile_url="",
            name="",
            headline=headline,
            location=location,
            company=company,
            search_query=query,
            source=source,
            source_url=source_url,
            confidence=0.2,
            review_status="needs_review",
            notes=["profile_url_missing"],
        )
        return candidate, "profile_url_missing"
    if not name:
        candidate = SearchCandidate(
            profile_url=profile_url,
            name="",
            headline=headline,
            location=location,
            company=company,
            search_query=query,
            source=source,
            source_url=source_url,
            confidence=0.4 if headline else 0.3,
            review_status="needs_review",
            notes=["name_missing"],
        )
        return candidate, "name_missing"

    notes: list[str] = []
    if not headline:
        notes.append("headline_missing")
    if not location:
        notes.append("location_missing")

    candidate = SearchCandidate(
        profile_url=profile_url,
        name=name,
        headline=headline,
        location=location,
        company=company,
        search_query=query,
        source=source,
        source_url=source_url,
        confidence=0.9 if (headline and location) else (0.8 if headline else 0.6),
        review_status="verified" if headline else "needs_review",
        notes=notes,
    )
    return candidate, "ok"


def parse_search_results_html(
    html: str,
    *,
    query: str = "",
    source: str = "",
    source_url: str = "",
) -> ParseResult:
    """Parse a people-search result page into candidates.

    Each profile URL is associated with **its own** card: a mutual
    connection never becomes the name of the result, and a card never
    contributes the text of another card.
    """
    diagnostics = ParseDiagnostics()
    soup = BeautifulSoup(html or "", "html.parser")
    cards = _card_containers(soup)
    diagnostics.cards = len(cards)

    records: list[SearchCandidate] = []
    seen: dict[str, SearchCandidate] = {}

    if not cards:
        # No card container: fall back to the profile anchors themselves so
        # a changed layout still yields the URLs (without invented data).
        cards = []
        anchors = soup.select('a[href*="/in/"]')
        diagnostics.profile_links = len(anchors)
        for anchor in anchors:
            url = canonical_profile_url(anchor.get("href") or "")
            if not url:
                diagnostics.rejected.append(anchor.get("href") or "")
                continue
            if url in seen:
                diagnostics.duplicates += 1
                continue
            candidate = SearchCandidate(
                profile_url=url,
                name="",
                search_query=query,
                source=source,
                source_url=source_url,
                confidence=0.3,
                review_status="needs_review",
                notes=["name_missing", "no_card_container"],
            )
            seen[url] = candidate
            records.append(candidate)
        diagnostics.records = len(records)
        return ParseResult(records=records, diagnostics=diagnostics)

    for card in cards:
        try:
            candidate, reason = parse_card(
                card, query=query, source=source, source_url=source_url
            )
        except Exception as exc:  # defensive: one broken card must not stop the page
            diagnostics.errors.append(f"CARD_PARSE_FAILED: {exc}")
            continue
        if candidate is None:
            diagnostics.rejected.append(reason)
            continue
        if candidate.profile_url:
            diagnostics.profile_links += 1
            if candidate.profile_url in seen:
                diagnostics.duplicates += 1
                continue
            seen[candidate.profile_url] = candidate
        records.append(candidate)

    diagnostics.records = len(records)
    return ParseResult(records=records, diagnostics=diagnostics)
