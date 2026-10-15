"""Cross-origin iframe form inspection (scan-only, never fill/submit).

Many custom career frontends (e.g. careers.airbnb.com) embed the real ATS
application (e.g. job-boards.greenhouse.io/embed/...) in an ``<iframe>``.
The page-level FormScanner cannot see inside, so this module:

1. enumerates frames and counts native controls per frame (passive),
2. runs the shared BULK_EXTRACT_JS inside the richest frame,
3. builds FormField records with the shared ``_fields_from_bulk_metadata``,
   so iframe schemas are directly comparable to main-page scans.

Fill is deliberately NOT attempted here: Playwright locators anchored in
the main page go stale across the frame boundary and blind clicking
inside a third-party frame risks unintended side effects. The gap is
reported as provider evidence (FormEngine iframe support).
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse


FRAME_COUNT_JS = (
    "document.querySelectorAll('input,textarea,select').length"
)


def frame_inventory(page) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        frames = getattr(page, "frames", []) or []
    except Exception:
        return items
    for frame in frames:
        try:
            url = frame.url or ""
        except Exception:
            url = ""
        try:
            name = frame.name or ""
        except Exception:
            name = ""
        try:
            controls = int(frame.evaluate(FRAME_COUNT_JS) or 0)
            accessible = True
        except Exception:
            controls = -1
            accessible = False
        host = ""
        try:
            host = urlparse(url).netloc.lower()
        except Exception:
            pass
        try:
            from .redact import redact_url as _redact_url
            safe_url = _redact_url(url or "")[:500]
        except Exception:
            safe_url = "[URL-REDACTED]"
        items.append({
            "name": (name or "")[:120],
            "url": safe_url,
            "host": host,
            "controls": controls,
            "accessible": accessible,
            "is_main": (frame == getattr(page, "main_frame", None)),
        })
    return items


def richest_form_frame(page):
    """Return the richest non-challenge frame, or None.

    Delegates to the shared production selector
    (``apps.forms.scanner.find_application_frame``) so exploration and
    production choose the same frame. Challenge/CAPTCHA frames are
    excluded by URL classification and can never be selected here.
    """
    try:
        from apps.forms.scanner import find_application_frame
        return find_application_frame(page)
    except Exception:
        return None


def document_scan_fields(page) -> list:
    """Document-forced scan bypassing dialog scoping.

    Delegates to the shared production extractor
    (``apps.forms.scanner._document_scope_extract``) + normalizer — the
    same code path the production ``FormScanner`` now uses for its own
    dialog-blind fallback. No separate exploration-only algorithm.
    """
    from apps.forms.scanner import (
        _document_scope_extract,
        _fields_from_bulk_metadata,
        _parse_bulk_raw,
    )

    try:
        raw = _document_scope_extract(page)
    except Exception:
        return []
    items, _scoped = _parse_bulk_raw(raw)
    try:
        return _fields_from_bulk_metadata(items)
    except Exception:
        return []


def scan_frame_fields(frame) -> list:
    """Fields inside one frame via the shared production ``scan_frame``."""
    try:
        from apps.forms.scanner import scan_frame as _scan_frame
        return list(_scan_frame(frame).fields or [])
    except Exception:
        return []
