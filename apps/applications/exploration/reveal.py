"""Form-reveal + safe step-navigation helpers.

Conservative by construction: reveal triggers match Apply buttons only;
step navigation matches Next/Continue/Back only. FINAL submit controls
(Submit/Application send patterns) are NEVER returned as click targets —
see ``FINAL_SUBMIT_RE`` and the fixture test that enforces it.
"""

from __future__ import annotations

import re
import time

APPLY_RE = re.compile(
    r"^\s*(apply(\s+now|\s+for\s+this\s+job|\s+to\s+this\s+job)?|"
    r"apply\s+on\s+company\s+site|start\s+application|begin\s+application)\s*$",
    re.IGNORECASE,
)

NEXT_RE = re.compile(
    r"^\s*(next|continue|continue\s+to\s+next|save\s*(and|&)\s*continue|"
    r"next\s+step|continue\s+application)\s*[›>→]*\s*$",
    re.IGNORECASE,
)

BACK_RE = re.compile(r"^\s*(back|previous|go\s+back)\s*$", re.IGNORECASE)

# Irreversible final actions. Any button matching this must NEVER be
# clicked by the explorer (nor returned from next/back helpers).
FINAL_SUBMIT_RE = re.compile(
    r"(submit(\s+application|\s+my\s+application|\s+now)?|"
    r"send\s+application|complete\s+application|finish\s+application|"
    r"apply\s+and\s+submit|confirm\s+and\s+submit|submit\s+and\s+finish)",
    re.IGNORECASE,
)


def _visible_text(locator, *, limit: int = 120) -> str:
    try:
        if not locator.is_visible():
            return ""
        return (locator.inner_text() or "").strip()[:limit]
    except Exception:
        return ""


def _iter_candidates(page, *, selectors: str, limit: int = 40):
    try:
        root = page.locator(selectors)
        count = min(root.count(), limit)
    except Exception:
        return
    for i in range(count):
        try:
            yield root.nth(i)
        except Exception:
            continue


def find_apply_trigger(page):
    """Return the first visible Apply trigger, or None."""
    for locator in _iter_candidates(
        page, selectors="button, a, [role='button'], input[type='submit']"
    ):
        text = _visible_text(locator)
        if not text or FINAL_SUBMIT_RE.search(text):
            continue
        if APPLY_RE.match(text):
            return {"text": text, "locator": locator}
    return None


def find_step_control(page, *, direction: str = "next"):
    """Return a safe Next/Back control, or None. Never a final submit."""
    pattern = NEXT_RE if direction == "next" else BACK_RE
    for locator in _iter_candidates(
        page, selectors="button, a, [role='button'], input[type='button']"
    ):
        text = _visible_text(locator)
        if not text or FINAL_SUBMIT_RE.search(text):
            continue
        if pattern.match(text):
            return {"text": text, "locator": locator}
    return None


def click_and_settle(locator, *, settle_ms: int = 1200) -> bool:
    try:
        locator.scroll_into_view_if_needed(timeout=4000)
        locator.click(timeout=8000)
    except Exception:
        return False
    try:
        locator.page.wait_for_timeout(settle_ms)
    except Exception:
        time.sleep(settle_ms / 1000.0)
    return True


def wait_for_form_signal(page, *, timeout_ms: int = 12000) -> bool:
    """Poll for any form signal (form element, file input, controls in any
    frame). Returns True as soon as one appears. Passive: no interaction."""
    deadline = time.monotonic() + timeout_ms / 1000.0
    while time.monotonic() < deadline:
        try:
            if page.locator("form").count() > 0:
                return True
            if page.locator("input:not([type='hidden'])").count() > 0:
                return True
        except Exception:
            pass
        try:
            for frame in getattr(page, "frames", []) or []:
                try:
                    if frame.evaluate(
                        "document.querySelectorAll("
                        "'input,textarea,select').length") > 0:
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        try:
            page.wait_for_timeout(500)
        except Exception:
            time.sleep(0.5)
    return False


def scroll_probe(page, *, steps: int = 4) -> None:
    """Scroll down stepwise so lazily-rendered forms mount. No clicks."""
    for _ in range(max(1, steps)):
        try:
            page.evaluate("window.scrollBy(0, Math.floor(window.innerHeight*0.9))")
            page.wait_for_timeout(600)
        except Exception:
            return
    try:
        page.evaluate("window.scrollTo(0, 0)")
    except Exception:
        pass


def detect_reveal_pattern(*, form_visible_initially: bool,
                          trigger: dict | None,
                          clicked: bool,
                          scrolled: bool = False,
                          form_after_scroll: bool = False) -> str:
    if form_visible_initially:
        return "form_immediately_present"
    if trigger and clicked:
        return "apply_click_reveal"
    if trigger and not clicked:
        return "apply_trigger_no_click"
    if scrolled and form_after_scroll:
        # JS-rendered form mounted after scroll probing (Ashby pattern).
        return "scroll_reveal"
    return "no_form_no_trigger"
