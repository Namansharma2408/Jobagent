"""Browser-backed fetcher for Work at a Startup pages — authenticated session.

This module provides two access modes:

1. **Legacy** (``waas_browser_fetcher``): Launches the mandatory Chrome profile
   and attempts to use whatever session exists. If the session is missing/expired,
   WaaS renders a sign-in page and the adapter raises ``SourceAccessBlocked``.
   This is the fallback for backward compatibility with existing code.

2. **Authenticated** (``waas_authenticated_browser``): Requires
   ``JOBAGENT_WAAS_AUTHORIZED_BROWSER=1``. The operator logs in manually
   (via ``run_interactive_waas_login`` or ``manage.py
   company_intel_discover --interactive-login``), after which the session
   is verified and used for extraction.

Both modes use the **mandatory** Chrome profile (``apps.browser.manager``).
The profile carries a WaaS session only — never an
application-profile credential.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager

from playwright.sync_api import Error as PlaywrightError

from apps.browser import manager
from apps.browser.manager import install_dialog_guard
from apps.company_intel.sources.base import SourceError
from apps.company_intel.sources.waas_browser import (
    WaasAuthenticatedBrowser,
    waas_authenticated_browser,
)
from apps.pacing.controller import get_pacing_controller

logger = logging.getLogger(__name__)

_PROVIDER = "workatastartup"


# ----------------------------------------------------------------------
# Legacy fetcher (backward compatible)
# ----------------------------------------------------------------------


class _BrowserSession:
    """Legacy browser session — attempts to use existing cookies only.

    If the session is missing or expired, WaaS renders a sign-in page and
    the adapter raises :class:`SourceAccessBlocked` — detection only,
    never bypassed.
    """

    def __init__(self, headless: bool | None = None) -> None:
        self._headless = headless
        self._cm = None
        self._context = None
        self._page = None

    def __enter__(self) -> "_BrowserSession":
        self._cm = manager.discovery_context(headless=self._headless)
        self._context = self._cm.__enter__()
        self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        install_dialog_guard(self._page)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if self._cm is not None:
                self._cm.__exit__(exc_type, exc, tb)
        except Exception:  # noqa: BLE001 - close must never mask the real error
            logger.debug("[company_intel] browser close failed", exc_info=True)
        finally:
            self._cm = None
            self._context = None
            self._page = None

    def __call__(self, url: str) -> str:
        assert self._page is not None
        try:
            get_pacing_controller().provider_bucket(_PROVIDER).acquire()
        except Exception:  # pacing must never break discovery
            logger.debug("[company_intel] pacing bucket skipped", exc_info=True)
        try:
            self._page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        except PlaywrightError as exc:
            raise SourceError("navigation_failed", f"{url}: {exc}", retryable=True) from exc
        # Waas pages always carry the Inertia data-page attribute once hydrated.
        try:
            self._page.wait_for_selector("[data-page]", timeout=15_000)
        except PlaywrightError:
            logger.warning("[company_intel] no data-page at %s — returning raw HTML", url)
        return self._page.content()


@contextmanager
def waas_browser_fetcher(headless: bool | None = None):
    """Yield a ``fetch(url) -> str`` callable bound to one browser session.

    Legacy mode: does not verify authentication upfront. Use
    ``waas_authenticated_browser`` for the interactive authenticated flow.
    """
    with _BrowserSession(headless=headless) as session:
        yield session


# ----------------------------------------------------------------------
# Authenticated fetcher (new, interactive)
# ----------------------------------------------------------------------


# Re-export the authenticated browser context manager and class
__all__ = [
    "waas_browser_fetcher",
    "waas_authenticated_browser",
    "WaasAuthenticatedBrowser",
]
