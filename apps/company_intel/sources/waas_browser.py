"""Work at a Startup (YC) browser session management — human-supervised access.

This module mirrors the Indeed authorized-browser pattern
(``apps.jobboards.boards.indeed``) but for WaaS:

* Explicit opt-in via ``JOBAGENT_WAAS_AUTHORIZED_BROWSER=1``.
* The operator logs in manually; the agent never types credentials.
* Session state is classified from observable page evidence only.
* Failures are explicit outcomes, never coerced into empty success.
"""

from __future__ import annotations

import os
import time
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from typing import Any

from apps.company_intel.sources.base import SourceError
from apps.browser import manager
from apps.browser.manager import install_dialog_guard

# ============================================================
# Authorization boundary (fail-closed)
# ============================================================

WAAS_INTEGRATION_DOC = "docs/linkedin_jobs_integration.md"  # updated in Phase 6

WAAS_BLOCKED_MESSAGE = (
    "Work at a Startup live browser flows are disabled. "
    "Enable with JOBAGENT_WAAS_AUTHORIZED_BROWSER=1 after the operator "
    "has signed into Waas once in the shared browser profile. "
    "See the company intelligence docs for the authentication procedure."
)


class WaasAccessBlocked(RuntimeError):
    """Raised when a live WaaS browser flow is attempted while disabled."""


class WaasSessionBlocked(RuntimeError):
    """Raised when WaaS itself refuses the request (checkpoint, access denied, rate limit).

    Distinct from :class:`WaasAccessBlocked`: this means the *site* answered
    with a restriction, not that the code-level guard is closed.
    """

    def __init__(
        self,
        message: str,
        *,
        state: str,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.state = state
        self.retryable = retryable


class WaasBrowserClosed(RuntimeError):
    """Raised when the browser page is closed mid-run.

    The browser is visible in interactive mode, so the operator can close it.
    This is a state, not a failure: the source stops instead of retrying.
    """


def waas_authorized_browser_enabled() -> bool:
    """Browser mode requires an explicit environment opt-in."""
    value = os.getenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", "")
    return value.strip().lower() in {"1", "true", "yes", "on"}


def assert_live_waas_access_authorized() -> None:
    """Raise unless authorized browser mode is explicitly enabled.

    The guard remains fail-closed by default. Enabling it is an operator
    decision and still does not authorize CAPTCHA bypass.
    """
    if waas_authorized_browser_enabled():
        return
    raise WaasAccessBlocked(WAAS_BLOCKED_MESSAGE)


# ============================================================
# Session classification (pure, offline-testable)
# ============================================================

# Waas session states — exactly one per rendered page.
WAAS_USABLE = "usable"
WAAS_LOGIN_REQUIRED = "login_required"
WAAS_CHECKPOINT = "checkpoint"
WAAS_ACCESS_DENIED = "access_denied"
WAAS_RATE_LIMITED = "rate_limited"
WAAS_UNKNOWN = "unknown"

# Rate limiting markers (take precedence).
WAAS_RATE_LIMIT_MARKERS = (
    "too many requests",
    "unusual traffic",
    "rate limit",
    "429",
)

# Access denied markers (includes Cloudflare "attention required" per legacy behavior).
WAAS_ACCESS_DENIED_MARKERS = (
    "attention required",
    "access denied",
    "you don't have permission",
    "you do not have permission",
    "request blocked",
    "403",
    "429",
    "captcha",
)

# Checkpoint / challenge markers (Cloudflare, etc.) - ONLY for actual challenge pages.
# "attention required", "access denied", "captcha", "403", "429" are treated as
# access_blocked (SourceAccessBlocked) per legacy behavior.
WAAS_CHECKPOINT_MARKERS = (
    "just a moment",
    "checking your browser",
    "enable javascript and cookies",
    "verify you are human",
    "security check",
    "i'm not a robot",
    "i am not a robot",
)

# Login wall markers — page explicitly requires sign-in for content.
WAAS_LOGIN_WALL_MARKERS = (
    "sign in to see companies",
    "sign in to see jobs",
    "sign in to view",
    "please sign in to continue",
    "you must be signed in",
    "sign in to apply",
    "log in with email",
    "please provide your email address",
    "send login link",
    "log in with username and password instead",
)

# Sign-out evidence (not a wall; public content may still render).
WAAS_SIGNOUT_MARKERS = (
    "create an account or sign in",
    "sign in to see your",
    "sign in or create an account",
)


@dataclass(frozen=True)
class WaasSession:
    """Classification of one rendered WaaS page."""

    state: str
    reason: str = ""
    retryable: bool = False

    @property
    def is_usable(self) -> bool:
        return self.state == WAAS_USABLE

    @property
    def requires_manual_login(self) -> bool:
        return self.state == WAAS_LOGIN_REQUIRED

    @property
    def is_checkpoint(self) -> bool:
        return self.state == WAAS_CHECKPOINT

    @property
    def is_access_denied(self) -> bool:
        return self.state == WAAS_ACCESS_DENIED

    @property
    def is_rate_limited(self) -> bool:
        return self.state == WAAS_RATE_LIMITED


def has_waas_directory_data_page(html: str, url: str) -> bool:
    """Recognize the authenticated YC companies directory Inertia page."""
    from urllib.parse import urlparse
    from bs4 import BeautifulSoup
    import json

    parsed = urlparse(url)
    if (
        parsed.hostname != "www.workatastartup.com"
        or parsed.path.rstrip("/") != "/companies"
    ):
        return False

    try:
        node = BeautifulSoup(html or "", "html.parser").select_one("[data-page]")
        if node is None:
            return False

        payload = json.loads(node.get("data-page", "{}"))
        return (
            isinstance(payload, dict)
            and payload.get("component") == "jobs/public/pages/CompaniesV3Page"
        )
    except (ValueError, TypeError, AttributeError):
        return False


def classify_waas_session(
    url: str = "",
    text: str = "",
    title: str = "",
    *,
    has_data_page: bool = False,
) -> WaasSession:
    """Classify a rendered WaaS page using explicit observable evidence.

    Explicit rate-limit, checkpoint, access-denied and login-wall evidence
    takes precedence over the presence of an Inertia data-page attribute.
    A data-page is accepted as usable only when no such restriction is visible.
    """
    blob = f"{url or ''}\n{title or ''}\n{text or ''}".lower()
    title_blob = (title or "").lower()
    # YC redirects unauthenticated WaaS requests to its account login service.
    # This page also has an Inertia data-page element, so that element alone
    # must never be treated as proof of authentication.
    if (
        "account.ycombinator.com/magic" in blob
        or any(marker in blob for marker in WAAS_LOGIN_WALL_MARKERS)
    ):
        return WaasSession(
            WAAS_LOGIN_REQUIRED,
            "Y Combinator requires manual authentication",
            retryable=False,
        )
    if any(marker in blob for marker in WAAS_RATE_LIMIT_MARKERS):
        return WaasSession(
            WAAS_RATE_LIMITED,
            "WaaS reported rate limiting for this request",
            retryable=True,
        )

    if any(marker in blob for marker in WAAS_CHECKPOINT_MARKERS):
        return WaasSession(
            WAAS_CHECKPOINT,
            "WaaS presented a verification checkpoint",
            retryable=False,
        )

    if any(marker in blob for marker in WAAS_ACCESS_DENIED_MARKERS):
        return WaasSession(
            WAAS_ACCESS_DENIED,
            "WaaS denied access to the requested page",
            retryable=False,
        )

    if any(marker in blob for marker in WAAS_LOGIN_WALL_MARKERS):
        return WaasSession(
            WAAS_LOGIN_REQUIRED,
            "WaaS requires a signed-in session for this page",
            retryable=False,
        )

    if any(
        marker in title_blob
        for marker in ("sign in", "signin", "log in", "authenticate")
    ):
        return WaasSession(
            WAAS_LOGIN_REQUIRED,
            "WaaS page title indicates sign-in required",
            retryable=False,
        )

    if has_data_page:
        return WaasSession(WAAS_USABLE, "")

    return WaasSession(WAAS_UNKNOWN, "page did not match any known state")


# ============================================================
# Interactive authentication flow
# ============================================================

DEFAULT_AUTH_TIMEOUT_S = 300  # 5 minutes
DEFAULT_VERIFICATION_POLL_S = 3


class WaasAuthOutcome(Enum):
    """Explicit outcomes for the authentication flow."""

    SUCCESS = "success"
    EMPTY_SUCCESS = "empty_success"  # authenticated but directory returned zero companies
    PARTIAL = "partial"
    SESSION_EXPIRED = "session_expired"
    HUMAN_VERIFICATION_REQUIRED = "human_verification_required"
    ACCESS_DENIED = "access_denied"
    REQUEST_REJECTED = "request_rejected"
    NETWORK_FAILURE = "network_failure"
    PARSING_FAILURE = "parsing_failure"
    CANCELLED = "cancelled"


@dataclass
class WaasAuthResult:
    """Result of the interactive authentication flow."""

    outcome: WaasAuthOutcome
    message: str = ""
    companies_found: int = 0
    page_html: str | None = None
    session: WaasSession | None = None


def _page_is_closed(page: Any) -> bool:
    """Return True only when Playwright positively reports a closed page."""
    try:
        return page.is_closed() is True
    except Exception:
        return False


def _load_page_with_session_check(
    page,
    url: str | None = None,
    *,
    navigate: bool = True,
    wait_selector: str = "[data-page]",
    timeout_ms: int = 30_000,
    selector_timeout_ms: int = 15_000,
) -> tuple[str, WaasSession]:
    """Navigate to or inspect the current page and classify its session.

    ``navigate=False`` is used while the operator is signing in. It prevents
    polling from repeatedly navigating away from an in-progress login flow.
    """
    if page is None or _page_is_closed(page):
        raise WaasBrowserClosed("Browser page is closed.")

    if navigate:
        if not url:
            raise ValueError("url is required when navigate=True")
        try:
            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=timeout_ms,
            )
        except Exception as exc:
            if _page_is_closed(page):
                raise WaasBrowserClosed("Browser page closed during navigation.") from exc
            raise SourceError(
                "navigation_failed",
                f"{url}: {exc}",
                retryable=True,
            ) from exc

    try:
        current_url = page.url
    except Exception as exc:
        raise WaasBrowserClosed("Browser page is no longer available.") from exc

    if _page_is_closed(page):
        raise WaasBrowserClosed("Browser page is closed.")

    try:
        page.wait_for_selector(
            wait_selector,
            timeout=selector_timeout_ms,
        )
        has_data_page = True
    except Exception:
        # A missing selector is expected on login/challenge pages. The page
        # is still inspected below so its visible state can be classified.
        has_data_page = False

    try:
        html = page.content()
    except Exception as exc:
        if _page_is_closed(page):
            raise WaasBrowserClosed("Browser page closed while reading content.") from exc
        raise SourceError(
            "page_read_failed",
            str(exc),
            retryable=True,
        ) from exc

    text = ""
    try:
        text = page.locator("body").inner_text(timeout=3_000) or ""
    except Exception:
        pass

    title = ""
    try:
        title = page.title() or ""
    except Exception:
        pass

    session = classify_waas_session(
        current_url,
        text,
        title=title,
        has_data_page=has_data_page,
    )
    return html, session


def run_interactive_waas_login(
    *,
    headless: bool = False,
    auth_timeout_s: int = DEFAULT_AUTH_TIMEOUT_S,
    verification_poll_s: int = DEFAULT_VERIFICATION_POLL_S,
    directory_url: str = "https://www.workatastartup.com/companies",
    cdp_url: str | None = None,
) -> WaasAuthResult:
    """Run human-supervised WaaS authentication and verify the directory.

    The directory is opened once initially. During manual login, the current
    page is inspected without navigation. After authentication, the flow
    returns to the directory once if the operator finished on another URL.
    """
    assert_live_waas_access_authorized()
    start_time = time.time()
    last_session: WaasSession | None = None

    with waas_authenticated_browser(
        headless=headless,
        directory_url=directory_url,
        cdp_url=cdp_url,
    ) as browser:
        page = browser.page
        if page is None:
            return WaasAuthResult(
                WaasAuthOutcome.NETWORK_FAILURE,
                "Authenticated browser did not provide a page.",
            )
        install_dialog_guard(page)

        try:
            current_url = page.url or ""
            already_on_directory = (
                "www.workatastartup.com" in current_url
                and "/companies" in current_url
            )

            html, session = _load_page_with_session_check(
                page,
                directory_url,
                navigate=not already_on_directory,
            )
            last_session = session
        except WaasBrowserClosed:
            return WaasAuthResult(
                WaasAuthOutcome.CANCELLED,
                "Browser page was closed before authentication could start.",
            )
        except SourceError as exc:
            outcome = (
                WaasAuthOutcome.NETWORK_FAILURE
                if exc.retryable
                else WaasAuthOutcome.REQUEST_REJECTED
            )
            return WaasAuthResult(
                outcome,
                f"Initial navigation failed: {exc}",
            )

        if session.is_checkpoint:
            return WaasAuthResult(
                WaasAuthOutcome.HUMAN_VERIFICATION_REQUIRED,
                "WaaS presented a verification checkpoint.",
                session=session,
            )
        if session.is_access_denied:
            return WaasAuthResult(
                WaasAuthOutcome.ACCESS_DENIED,
                "WaaS denied access to the directory.",
                session=session,
            )
        if session.is_rate_limited:
            return WaasAuthResult(
                WaasAuthOutcome.NETWORK_FAILURE,
                "WaaS rate limited the initial request.",
                session=session,
            )

        if session.is_usable:
            from bs4 import BeautifulSoup

            print("\n========== WAAS LIVE DEBUG ==========")
            print("Current URL:", page.url)
            print("Page title:", page.title())
            print("HTML length:", len(html))

            soup = BeautifulSoup(html, "html.parser")

            print("Company cards:", len(soup.select("div.flex.items-start.gap-3.p-4")))
            print("Company links:", len(soup.select('a[href*="/companies/"]')))

            data_page = soup.select_one("[data-page]")
            inertia_component = None
            if data_page:
                import json
                try:
                    data = json.loads(data_page.get("data-page", "{}"))
                    inertia_component = data.get("component")
                    print("Inertia component:", inertia_component)
                except (ValueError, TypeError):
                    print("Inertia data could not be parsed")

            print("====================================\n")

            # Verify we're on the authenticated directory page (CompaniesV3Page).
            # Other pages (e.g. HomeV2Page) may have a data-page but are not the directory.
            if inertia_component == "jobs/public/pages/CompaniesV3Page":
                companies = _count_companies_in_html(html)
                # The current directory is client-rendered from Algolia; a valid
                # authenticated Inertia shell can contain zero server-rendered
                # company cards. The adapter performs the authoritative Algolia
                # request and validates its response after this login check.
                return WaasAuthResult(
                    WaasAuthOutcome.SUCCESS,
                    (
                        "Existing authenticated session verified; "
                        "Algolia will perform directory discovery."
                    ),
                    companies_found=companies,
                    page_html=html,
                    session=session,
                )
            # Not on the directory page — fall through to manual login flow
            # (or return SESSION_EXPIRED if headless).

        if not headless:
            try:
                current_url = page.url
            except Exception:
                current_url = directory_url
            print("\\n" + "=" * 60)
            print("WORK AT A STARTUP — MANUAL LOGIN REQUIRED")
            print("=" * 60)
            print(f"Browser opened at: {current_url}")
            print("Please complete the login manually.")
            print("The agent will inspect the current page automatically.")
            print("Do not close the browser window.")
            print("=" * 60 + "\\n")

        while time.time() - start_time < auth_timeout_s:
            if _page_is_closed(page):
                return WaasAuthResult(
                    WaasAuthOutcome.CANCELLED,
                    "Browser page was closed during authentication.",
                    session=last_session,
                )

            try:
                html, session = _load_page_with_session_check(
                    page,
                    navigate=False,
                    selector_timeout_ms=2_000,
                )
                last_session = session
            except WaasBrowserClosed:
                return WaasAuthResult(
                    WaasAuthOutcome.CANCELLED,
                    "Browser page was closed during authentication.",
                    session=last_session,
                )
            except SourceError as exc:
                if exc.retryable:
                    time.sleep(verification_poll_s)
                    continue
                return WaasAuthResult(
                    WaasAuthOutcome.REQUEST_REJECTED,
                    f"Could not inspect the current page: {exc}",
                    session=last_session,
                )

            if session.is_checkpoint:
                return WaasAuthResult(
                    WaasAuthOutcome.HUMAN_VERIFICATION_REQUIRED,
                    "WaaS presented a verification checkpoint.",
                    session=session,
                )
            if session.is_access_denied:
                return WaasAuthResult(
                    WaasAuthOutcome.ACCESS_DENIED,
                    "WaaS denied access during authentication.",
                    session=session,
                )
            if session.is_rate_limited:
                time.sleep(verification_poll_s * 2)
                continue

            if session.is_usable:
                try:
                    current_url = (page.url or "").rstrip("/")
                except Exception:
                    return WaasAuthResult(
                        WaasAuthOutcome.CANCELLED,
                        "Browser page is no longer available.",
                        session=session,
                    )

                if current_url != directory_url.rstrip("/"):
                    try:
                        html, session = _load_page_with_session_check(
                            page,
                            directory_url,
                            navigate=True,
                        )
                        last_session = session
                    except WaasBrowserClosed:
                        return WaasAuthResult(
                            WaasAuthOutcome.CANCELLED,
                            "Browser page was closed while reopening the directory.",
                            session=last_session,
                        )
                    except SourceError as exc:
                        if exc.retryable:
                            time.sleep(verification_poll_s)
                            continue
                        return WaasAuthResult(
                            WaasAuthOutcome.REQUEST_REJECTED,
                            f"Could not reopen the directory: {exc}",
                            session=last_session,
                        )

                if not session.is_usable:
                    time.sleep(verification_poll_s)
                    continue

                # Verify the Inertia component is the authenticated directory.
                from bs4 import BeautifulSoup
                import json
                soup = BeautifulSoup(html, "html.parser")
                data_page = soup.select_one("[data-page]")
                inertia_component = None
                if data_page:
                    try:
                        data = json.loads(data_page.get("data-page", "{}"))
                        inertia_component = data.get("component")
                    except (ValueError, TypeError):
                        pass
                if inertia_component != "jobs/public/pages/CompaniesV3Page":
                    time.sleep(verification_poll_s)
                    continue

                companies = _count_companies_in_html(html)
                # Do not use the legacy card selector as an authentication
                # check: the live directory is populated asynchronously by
                # Algolia. The adapter validates the real discovery response.
                return WaasAuthResult(
                    WaasAuthOutcome.SUCCESS,
                    (
                        "Manual authentication successful; authenticated "
                        "directory shell verified. Algolia discovery follows."
                    ),
                    companies_found=companies,
                    page_html=html,
                    session=session,
                )

            time.sleep(verification_poll_s)

        return WaasAuthResult(
            WaasAuthOutcome.SESSION_EXPIRED,
            f"Manual authentication timed out after {auth_timeout_s}s.",
            session=last_session,
        )


def _count_companies_in_html(html: str) -> int:
    """
    Count company cards using the currently verified directory selector.

    Returns zero when the expected card structure is absent.
    """
    from bs4 import BeautifulSoup

    if not html or not html.strip():
        return 0

    try:
        doc = BeautifulSoup(html, "html.parser")
        cards = doc.select("div.flex.items-start.gap-3.p-4")
        return len(cards)
    except Exception:
        return 0

# ============================================================
# Authenticated browser fetcher (replaces waas_site._BrowserSession)
# ============================================================


class WaasAuthenticatedBrowser:
    """Authenticated WaaS browser using either an isolated profile or CDP."""

    def __init__(
        self,
        headless: bool | None = None,
        directory_url: str = "https://www.workatastartup.com/companies",
        *,
        cdp_url: str | None = None,
    ) -> None:
        self._headless = headless
        self._directory_url = directory_url
        self._cdp_url = cdp_url
        self._cm = None
        self._context = None
        self._page = None
        self._owns_page = False

    def __enter__(self) -> "WaasAuthenticatedBrowser":
        assert_live_waas_access_authorized()

        if self._cdp_url:
            from apps.browser.manager import attach_cdp_context

            self._cm = attach_cdp_context(self._cdp_url)
            self._context = self._cm.__enter__()

            # Reuse an already authenticated YC directory tab.
            # Never navigate or close the operator's existing tabs.
            self._page = next(
                (
                    page
                    for page in self._context.all_pages()
                    if (
                        not page.is_closed()
                        and "www.workatastartup.com/companies"
                        in page.url
                    )
                ),
                None,
            )

            # Only create a new tab if no YC directory tab exists.
            if self._page is None:
                self._page = self._context.new_page()
                self._owns_page = True

        else:
            self._cm = manager.discovery_context(headless=self._headless)
            self._context = self._cm.__enter__()
            self._page = (
                self._context.pages[0]
                if self._context.pages
                else self._context.new_page()
            )

        install_dialog_guard(self._page)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if self._owns_page and self._page is not None:
                try:
                    self._page.close()
                except Exception:
                    pass

            if self._cm is not None:
                self._cm.__exit__(exc_type, exc, tb)
        finally:
            self._cm = None
            self._context = None
            self._page = None
            self._owns_page = False

    def fetch(self, url: str) -> tuple[str, WaasSession]:
        assert self._page is not None
        return _load_page_with_session_check(self._page, url)

    def fetch_directory(self) -> tuple[str, WaasSession]:
        return self.fetch(self._directory_url)

    def fetch_company(self, slug: str) -> tuple[str, WaasSession]:
        return self.fetch(
            f"https://www.workatastartup.com/companies/{slug}"
        )

    def fetch_job(self, job_id: str) -> tuple[str, WaasSession]:
        return self.fetch(
            f"https://www.workatastartup.com/jobs/{job_id}"
        )

    @property
    def page(self):
        return self._page

    @property
    def context(self):
        return self._context


@contextmanager
def waas_authenticated_browser(
    headless: bool | None = None,
    directory_url: str = "https://www.workatastartup.com/companies",
    *,
    cdp_url: str | None = None,
):
    """Yield an authenticated WaaS browser.

    When cdp_url is provided, attach to an existing dedicated Chrome
    instance. Otherwise, use the configured shared browser profile.
    """
    browser = WaasAuthenticatedBrowser(
        headless=headless,
        directory_url=directory_url,
        cdp_url=cdp_url,
    )
    with browser:
        yield browser
