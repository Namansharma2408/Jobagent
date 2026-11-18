"""Parsing helpers for server-rendered Inertia/React pages.

These pages carry a ``<div data-page='{...json...}'>`` attribute with the
full Inertia page object. The JSON is the preferred extraction surface;
the rendered DOM is the fallback. Neither depends on Tailwind class names
except where unavoidable (the Waas directory cards carry no other hooks).
"""

from __future__ import annotations

import html as html_module
import json
import re
from typing import Any

from bs4 import BeautifulSoup

_DATA_PAGE_PREFIX = "data-page='"


def extract_data_page(raw_html: str) -> dict[str, Any] | None:
    """Return the decoded Inertia ``data-page`` JSON, or None."""
    start = raw_html.find(_DATA_PAGE_PREFIX)
    if start < 0:
        return None
    i = start + len(_DATA_PAGE_PREFIX)
    j = raw_html.find("'", i)
    if j < 0:
        return None
    segment = html_module.unescape(raw_html[i:j])
    try:
        data = json.loads(segment)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def soup(raw_html: str) -> BeautifulSoup:
    return BeautifulSoup(raw_html, "html.parser")


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = " ".join(value.split())
    return text or None


_WS_RE = re.compile(r"\s+")


def collapse_ws(value: str | None) -> str | None:
    """Collapse all whitespace runs (newlines inside cells etc.)."""
    if value is None:
        return None
    text = _WS_RE.sub(" ", value).strip()
    return text or None


def parse_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    match = re.search(r"[\d,]+", str(value))
    if not match:
        return None
    try:
        return int(match.group(0).replace(",", ""))
    except ValueError:
        return None


def parse_team_size_chip(chip: str) -> int | None:
    """'20 people' -> 20 (best-effort; '1-10 people' takes the lower bound)."""
    match = re.match(r"\s*([\d,]+)(?:\s*[-–]\s*([\d,]+))?\s*people", chip or "", re.I)
    if not match:
        return None
    return parse_int(match.group(1))


def split_dot_separated(meta_text: str) -> list[str]:
    """Split 'Jakarta, ID · Fulltime · 3+ Years' on the middle dot."""
    if not meta_text:
        return []
    parts = []
    for part in meta_text.split("·"):
        cleaned = collapse_ws(part)
        if cleaned:
            parts.append(cleaned)
    return parts


_WS_TYPE_RE = re.compile(r"^(full|part)[- ]?time$|^intern(ship)?$|^contract$|^temporary$", re.I)
_VISA_RE = re.compile(r"visa|sponsor", re.I)
_EXPERIENCE_RE = re.compile(r"^\d+(\.\d+)?\+?\s*years?$", re.I)
_EQUITY_RE = re.compile(r"^\d+(\.\d+)?\s*%$")
_MONEY_RE = re.compile(r"[$£€₹]|\b(usd|gbp|eur|inr)\b|\/\s?month|monthly|salary", re.I)


def classify_job_meta_segment(segment: str) -> tuple[str, str]:
    """Classify one dot-separated segment of a directory job row.

    Returns (kind, value) where kind is one of:
    ``location`` | ``employment_type`` | ``visa`` | ``experience`` |
    ``salary`` | ``equity`` | ``other``.
    """
    text = collapse_ws(segment) or ""
    if _WS_TYPE_RE.match(text):
        return "employment_type", text
    if _VISA_RE.search(text):
        return "visa", text
    if _EXPERIENCE_RE.match(text):
        return "experience", text
    if _EQUITY_RE.match(text):
        return "equity", text
    if _MONEY_RE.search(text):
        return "salary", text
    return "location", text
