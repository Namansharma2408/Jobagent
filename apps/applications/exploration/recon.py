"""Page reconnaissance helpers (navigation/DOM/a11y/network/console)."""

from __future__ import annotations

import time
from typing import Any

from .redact import redact_headers, redact_url, sanitize_text

DOM_COUNT_JS = """() => ({
  forms: document.querySelectorAll('form').length,
  inputs: document.querySelectorAll('input').length,
  textareas: document.querySelectorAll('textarea').length,
  selects: document.querySelectorAll('select').length,
  buttons: document.querySelectorAll('button').length,
  links: document.querySelectorAll('a[href]').length,
  dialogs: document.querySelectorAll("[role='dialog'],[aria-modal='true']").length,
  iframes: document.querySelectorAll('iframe').length,
  shadowHosts: Array.from(document.querySelectorAll('*')).filter(e => e.shadowRoot).length,
})"""

NAV_TIMING_JS = """() => {
  try {
    const t = performance.getEntriesByType('navigation')[0];
    if (!t) return {};
    return {domContentLoaded: t.domContentLoadedEventEnd, load: t.loadEventEnd,
            duration: t.duration, type: t.type};
  } catch (e) { return {}; }
}"""

A11Y_JS = """() => {
  const out = [];
  const els = document.querySelectorAll('input,textarea,select,button,[role]');
  for (let i = 0; i < Math.min(els.length, 200); i++) {
    const el = els[i];
    out.push({tag: (el.tagName||'').toLowerCase(), role: el.getAttribute('role')||'',
              label: el.getAttribute('aria-label')||'', name: el.getAttribute('name')||'',
              text: (el.innerText||'').slice(0,120)});
  }
  return out;
}"""

IFRAME_JS = """() => Array.from(document.querySelectorAll('iframe'))
  .slice(0,20).map(f => ({src: (f.getAttribute('src')||'').slice(0,300),
                          title: (f.getAttribute('title')||'').slice(0,200)}))"""

ERROR_SELECTOR = ("[aria-invalid='true'], .error, .field-error, "
                  "[role='alert'], .validation-error")

CHALLENGE_TERMS = (
    "just a moment", "captcha", "verify you are human",
    "checking your browser", "unusual traffic", "access denied",
    "please verify", "verify it's you", "security check",
    "attention required", "are you a robot",
)


def detect_challenge(title: str, body_sample: str) -> str:
    blob = f"{title or ''} {body_sample or ''}".lower()[:4000]
    for term in CHALLENGE_TERMS:
        if term in blob:
            return term
    return ""


class NetworkTap:
    """Collect request/response metadata only (no bodies, no secrets)."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.responses: list[dict[str, Any]] = []

    def attach(self, page) -> None:
        try:
            page.on("request", self._on_request)
            page.on("response", self._on_response)
        except Exception:
            pass

    def _on_request(self, request) -> None:
        try:
            self.requests.append({
                "method": (request.method or "")[:10],
                "url": redact_url(request.url or "")[:500],
                "resource": (getattr(request, "resource_type", "") or "")[:30],
            })
        except Exception:
            pass

    def _on_response(self, response) -> None:
        try:
            headers = {}
            try:
                headers = redact_headers(response.headers or {})
            except Exception:
                pass
            self.responses.append({
                "status": getattr(response, "status", 0),
                "url": redact_url(response.url or "")[:500],
                "content_type": str(headers.get("content-type", ""))[:120],
            })
        except Exception:
            pass


class ConsoleTap:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    def attach(self, page) -> None:
        try:
            page.on("console", self._on_console)
            page.on("pageerror", self._on_page_error)
        except Exception:
            pass

    def _on_console(self, message) -> None:
        try:
            kind = getattr(message, "type", "")
            if kind not in ("error", "warning"):
                return
            text = ""
            try:
                text = sanitize_text(message.text or "", limit=1000)
            except Exception:
                pass
            self.entries.append({"kind": kind, "text": text})
        except Exception:
            pass

    def _on_page_error(self, error) -> None:
        try:
            self.entries.append(
                {"kind": "pageerror", "text": sanitize_text(str(error), limit=1000)})
        except Exception:
            pass


def safe_evaluate(page, js: str, default):
    try:
        return page.evaluate(js)
    except Exception:
        return default


def dom_counts(page) -> dict[str, Any]:
    result = safe_evaluate(page, DOM_COUNT_JS, {})
    return result if isinstance(result, dict) else {}


def navigation_timing(page) -> dict[str, Any]:
    result = safe_evaluate(page, NAV_TIMING_JS, {})
    return result if isinstance(result, dict) else {}


def accessibility_sample(page) -> list[dict[str, Any]]:
    result = safe_evaluate(page, A11Y_JS, [])
    return result if isinstance(result, list) else []


def iframe_inventory(page) -> list[dict[str, Any]]:
    result = safe_evaluate(page, IFRAME_JS, [])
    items = result if isinstance(result, list) else []
    return [{**m, "src": redact_url(m.get("src", ""))} for m in items
            if isinstance(m, dict)]


def validation_signals(page) -> dict[str, Any]:
    try:
        nodes = page.locator(ERROR_SELECTOR)
        count = min(nodes.count(), 20)
    except Exception:
        return {"error_count": 0, "errors": []}
    errors: list[str] = []
    for i in range(count):
        try:
            text = (nodes.nth(i).inner_text() or "").strip()[:300]
            if text:
                errors.append(sanitize_text(text, limit=300))
        except Exception:
            continue
    return {"error_count": len(errors), "errors": errors}


def page_text_sample(page, *, limit: int = 3000) -> str:
    try:
        return sanitize_text(page.locator("body").inner_text() or "", limit=limit)
    except Exception:
        return ""


def monotonic_ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)
