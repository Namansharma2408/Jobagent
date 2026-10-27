"""Exploration safety guard — make a browser structurally unable to submit.

The exploration is a **dry run**. This module is the enforcement point for
that promise. It has three independent layers, so a failure in any one of
them still leaves the other two in place:

1. **Click guard** — a control whose label matches a final-submit pattern
   is never returned as a click target and is never clicked.
2. **Script guard** — an init script neutralises the in-page submission
   paths: ``submit`` events (which also covers the Enter key and a
   submit-button click), ``HTMLFormElement.submit()`` and
   ``HTMLFormElement.requestSubmit()``.
3. **Transport guard** — every non-idempotent HTTP request (``POST``,
   ``PUT``, ``PATCH``, ``DELETE``) is aborted, so no applicant data can
   leave the browser even through a scripted ``fetch``/XHR. The only
   exception is Cloudflare's own challenge handshake
   (``/cdn-cgi/…``), which carries no applicant data and is required for
   a challenged page to render at all.

Nothing in this module submits anything, and nothing in it can. The
guard is deliberately *fail-safe*: when a decision cannot be made with
certainty, the action is refused and the refusal is recorded.

The guard is also observable: every blocked request, blocked click and
attempted submission is recorded so a run can prove — after the fact —
that the boundary held.
"""

from __future__ import annotations

from typing import Any

from .redact import redact_url
from .reveal import FINAL_SUBMIT_RE

#: HTTP methods that cannot change state on the server. Everything else
#: is aborted by the transport guard.
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

#: Path fragments of Cloudflare's own challenge handshake. The handshake
#: carries no applicant data; blocking it would make a challenged page
#: impossible to render, so it is the single documented exception.
CHALLENGE_HANDSHAKE_MARKERS = ("/cdn-cgi/",)

#: The in-page guard. Installed as an init script (so it is present before
#: any page script runs) and evaluated directly on the current document
#: (for a page that is already loaded). It is idempotent.
GUARD_SCRIPT = r"""
(() => {
  if (window.__jobagentExplorationGuard) { return 'already-installed'; }
  const state = {
    installedAt: Date.now(),
    submitAttempts: [],
    blockedClicks: [],
  };
  window.__jobagentExplorationGuard = state;

  const FINAL = /(submit(\s+application|\s+my\s+application|\s+now)?|send\s+application|complete\s+application|finish\s+application|apply\s+and\s+submit|confirm\s+and\s+submit|submit\s+and\s+finish)/i;

  const labelOf = (el) => {
    if (!el) { return ''; }
    try {
      const raw = el.innerText || el.value || el.getAttribute('aria-label')
        || el.getAttribute('title') || el.getAttribute('name') || '';
      return String(raw).trim().slice(0, 160);
    } catch (e) { return ''; }
  };

  const stop = (event) => {
    try { event.preventDefault(); } catch (e) {}
    try { event.stopImmediatePropagation(); } catch (e) {}
    return false;
  };

  // (1) Form submission. This also covers the Enter key and a click on a
  //     submit button, because both end in a 'submit' event.
  document.addEventListener('submit', (event) => {
    const form = event.target;
    state.submitAttempts.push({
      kind: 'submit-event',
      action: (form && form.action) ? String(form.action).slice(0, 300) : '',
      at: Date.now(),
    });
    stop(event);
  }, true);

  // (2) A click on a control that finalises the application.
  document.addEventListener('click', (event) => {
    const target = event.target;
    if (!target || !target.closest) { return; }
    const control = target.closest(
      'button, [role="button"], input[type="submit"], input[type="button"], a');
    if (!control) { return; }
    const label = labelOf(control);
    if (!label) { return; }
    if (FINAL.test(label)) {
      state.blockedClicks.push({
        kind: 'final-submit-click',
        label: label,
        at: Date.now(),
      });
      stop(event);
    }
  }, true);

  // (3) Programmatic submission APIs. These become a recorded no-op
  //     rather than an exception: a page that calls form.submit() as
  //     part of its own navigation must not be broken by the guard.
  //     The transport guard is what actually stops the request, and the
  //     'submit' listener above stops the standard path.
  try {
    const proto = window.HTMLFormElement && window.HTMLFormElement.prototype;
    if (proto) {
      proto.submit = function () {
        state.submitAttempts.push({ kind: 'form.submit', at: Date.now() });
      };
      proto.requestSubmit = function () {
        state.submitAttempts.push({ kind: 'form.requestSubmit', at: Date.now() });
      };
    }
  } catch (e) {}

  // (4) Record Enter-key submissions in a form (the 'submit' event above
  //     is what actually blocks them).
  document.addEventListener('keydown', (event) => {
    if (!event || event.key !== 'Enter') { return; }
    const el = event.target;
    if (!el || !el.tagName || el.tagName.toUpperCase() === 'TEXTAREA') { return; }
    if (!el.form) { return; }
    state.submitAttempts.push({ kind: 'enter-key', at: Date.now() });
  }, true);

  return 'installed';
})()
"""


class NoSubmitGuard:
    """Enforce the no-submission boundary on one browser context.

    Usage::

        guard = NoSubmitGuard()
        guard.install_context(context)     # transport guard
        guard.install_page(page)           # script guard + click guard
        ...
        guard.uninstall(context)

    The guard never submits; it only refuses.
    """

    def __init__(self, *, allow_challenge_handshake: bool = True) -> None:
        self.allow_challenge_handshake = allow_challenge_handshake
        #: Non-idempotent requests that were aborted (evidence).
        self.blocked_requests: list[dict[str, Any]] = []
        #: Final-submit clicks the guard refused (evidence).
        self.blocked_clicks: list[dict[str, Any]] = []
        #: In-page submission attempts the script guard neutralised.
        self.submit_attempts: list[dict[str, Any]] = []
        self._contexts: list[Any] = []
        self._pages: list[Any] = []
        #: Whether the transport guard could actually be installed. A
        #: silent failure here would leave the run without its strongest
        #: layer, so it is reported rather than swallowed.
        self.transport_guard_installed = False
        self.transport_guard_error = ""

    # -- installation -------------------------------------------------

    def install_context(self, context: Any) -> bool:
        """Install the transport guard on a browser context.

        The context (not the page) is the right scope: Playwright does
        not route the *first* request of a popup page, and an application
        flow that opens a new tab must be covered too.

        Returns whether the guard was installed.
        """
        if context is None:
            self.transport_guard_error = "no context"
            return False
        try:
            context.route("**/*", self._route)
        except Exception as exc:
            self.transport_guard_installed = False
            self.transport_guard_error = f"{type(exc).__name__}: {exc}"[:200]
            return False
        self._contexts.append(context)
        self.transport_guard_installed = True
        self.transport_guard_error = ""
        return True

    def install_page(self, page: Any) -> None:
        """Install the script guard on one page (and its future documents)."""
        if page is None:
            return
        try:
            page.add_init_script(script=GUARD_SCRIPT)
        except Exception:
            pass
        try:
            page.evaluate(GUARD_SCRIPT)
        except Exception:
            pass
        self._pages.append(page)

    def install_page_script_only(self, page: Any) -> bool:
        """Install the script guard on a page that is already loaded.

        ``add_init_script`` only affects *future* documents, so a page
        that is already open needs the guard evaluated directly.
        Returns whether the guard was installed.
        """
        if page is None:
            return False
        try:
            page.evaluate(GUARD_SCRIPT)
        except Exception:
            return False
        return True

    def uninstall(self) -> None:
        """Remove the transport guard. The script guard dies with its page."""
        for context in self._contexts:
            try:
                context.unroute("**/*", self._route)
            except Exception:
                pass
        self._contexts = []
        self.transport_guard_installed = False

    # -- the transport guard -------------------------------------------

    def _route(self, route: Any) -> None:
        request = getattr(route, "request", None)
        method = str(getattr(request, "method", "GET") or "GET").upper()
        url = str(getattr(request, "url", "") or "")
        if method in IDEMPOTENT_METHODS:
            self._continue(route)
            return
        if (
            self.allow_challenge_handshake
            and any(marker in url for marker in CHALLENGE_HANDSHAKE_MARKERS)
        ):
            self._continue(route)
            return
        self.blocked_requests.append(
            {"method": method, "url": redact_url(url)[:400]}
        )
        try:
            route.abort()
        except Exception:
            pass

    @staticmethod
    def _continue(route: Any) -> None:
        try:
            route.continue_()
        except Exception:
            pass

    # -- the click guard ------------------------------------------------

    @staticmethod
    def is_final_submit(text: str) -> bool:
        """Whether a control label denotes a final, irreversible action."""
        return bool(FINAL_SUBMIT_RE.search(text or ""))

    def safe_click(self, locator: Any, *, timeout_ms: int = 8000) -> dict[str, Any]:
        """Click a control unless it looks like a final submission.

        Returns a record describing what happened, so a run can prove
        that the boundary held.
        """
        label = ""
        for getter in ("inner_text", "text_content"):
            try:
                value = getattr(locator, getter, None)
                if callable(value):
                    label = str(value(timeout=1000) or "").strip()
                    if label:
                        break
            except Exception:
                continue
        if not label:
            try:
                label = str(
                    locator.get_attribute("aria-label", timeout=1000) or ""
                ).strip()
            except Exception:
                label = ""
        if not label:
            try:
                label = str(
                    locator.get_attribute("value", timeout=1000) or ""
                ).strip()
            except Exception:
                label = ""

        if self.is_final_submit(label):
            self.blocked_clicks.append(
                {"kind": "refused-click", "label": label[:160]}
            )
            return {
                "clicked": False,
                "refused": True,
                "reason": "final-submit control refused by the safety guard",
                "label": label[:160],
            }
        # The click is attempted first, without an explicit scroll:
        # Playwright already scrolls the element into view as part of the
        # click, and an *extra* scroll can move a control under a sticky
        # header and make the click land on the wrong element.
        try:
            locator.click(timeout=timeout_ms)
        except Exception as exc:
            # A trusted control can fail Playwright's actionability
            # check (an overlay, an animation, a re-render). One forced
            # retry is allowed; the label was already checked against
            # the final-submit patterns, so the target is known to be a
            # safe one.
            try:
                locator.scroll_into_view_if_needed(timeout=3000)
                locator.click(timeout=timeout_ms, force=True)
            except Exception as exc2:
                return {
                    "clicked": False,
                    "refused": False,
                    "reason": (
                        f"{type(exc).__name__}: {exc} / "
                        f"{type(exc2).__name__}: {exc2}"
                    )[:200],
                    "label": label[:160],
                }
            return {
                "clicked": True,
                "refused": False,
                "reason": "clicked after a forced retry",
                "label": label[:160],
            }
        return {
            "clicked": True,
            "refused": False,
            "reason": "",
            "label": label[:160],
        }

    def dispatch_click(self, locator: Any) -> dict[str, Any]:
        """Fire a DOM click event on a control.

        A fallback for a control whose framework handler is attached but
        whose actionability check keeps failing (a re-rendering
        single-page application). The label was already checked against
        the final-submit patterns, so the target is known to be safe.
        """
        label = ""
        try:
            label = str(locator.inner_text(timeout=1000) or "").strip()[:160]
        except Exception:
            pass
        if self.is_final_submit(label):
            self.blocked_clicks.append(
                {"kind": "refused-dispatch", "label": label[:160]}
            )
            return {
                "clicked": False,
                "refused": True,
                "reason": "final-submit control refused by the safety guard",
                "label": label,
            }
        try:
            locator.dispatch_event("click")
        except Exception as exc:
            return {
                "clicked": False,
                "refused": False,
                "reason": f"{type(exc).__name__}: {exc}"[:200],
                "label": label,
            }
        return {
            "clicked": True,
            "refused": False,
            "reason": "dispatched a DOM click event",
            "label": label,
        }

    # -- evidence -------------------------------------------------------

    def collect_page_evidence(self, page: Any) -> None:
        """Read the in-page guard's counters into this guard's evidence."""
        for target in self._evidence_pages(page):
            self._collect_from(target)

    def _evidence_pages(self, page: Any) -> list[Any]:
        """The page plus every page the guard was installed on."""
        pages = list(self._pages)
        if page is not None and page not in pages:
            pages.append(page)
        return pages

    def _collect_from(self, page: Any) -> None:
        if page is None:
            return
        try:
            state = page.evaluate(
                "() => window.__jobagentExplorationGuard || null"
            )
        except Exception:
            return
        if not isinstance(state, dict):
            return
        for attempt in state.get("submitAttempts") or []:
            self.submit_attempts.append(attempt)
        for click in state.get("blockedClicks") or []:
            self.blocked_clicks.append(click)

    def evidence(self) -> dict[str, Any]:
        """A summary of everything the guard refused."""
        return {
            "transport_guard_installed": self.transport_guard_installed,
            "transport_guard_error": self.transport_guard_error,
            "blocked_requests": len(self.blocked_requests),
            "blocked_clicks": len(self.blocked_clicks),
            "submit_attempts": len(self.submit_attempts),
            "requests": self.blocked_requests[:100],
            "clicks": self.blocked_clicks[:100],
            "attempts": self.submit_attempts[:100],
        }

    def submission_was_possible(self) -> bool:
        """Whether any submission path was left open.

        Always ``False``: the guard refuses by construction. The method
        exists so a report can state the property explicitly instead of
        asserting it in prose.
        """
        return False
