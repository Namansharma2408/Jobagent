"""
Universal authentication engine.

Logs in or signs up on ANY website using credentials from the .env file,
behaving as human-like as possible:

    EMAIL       -> default login email  (required)
    PASSWORD    -> default password     (required)
    <SITE>_EMAIL / <SITE>_PASSWORD      -> optional per-site override,
        e.g. LINKEDIN_EMAIL=... INDEED_PASSWORD=...

Capabilities
------------
- Detects email/username/password fields on any page (including iframes).
- Detects login vs signup vs MFA vs challenge pages.
- Types character-by-character with randomized delays so React/Vue apps and
  keystroke-detection scripts see realistic input.
- Handles multi-step logins (email -> "Next" -> password).
- Verifies success/failure after submit (error banners, redirects, logout
  indicators) and retries.
- On CAPTCHA/challenge or MFA/OTP screens it pauses for manual resolution in
  the visible browser instead of failing (raises if headless).

Honest limits: it cannot solve CAPTCHAs by itself, cannot read your mailbox
for OTP codes, and OAuth-only sites need one manual login (afterwards the
persistent browser profile in data/browser_profile keeps the session).

Usage:
    from apps.authagent.auth_universal import UniversalAuth

    ua = UniversalAuth(context)
    result = ua.login(url="https://example.com/login", site="linkedin")
"""

from __future__ import annotations

import os
import random
import re
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import Frame, Locator, Page

from apps.core.logging import get_logger, log_exception


logger = get_logger(__name__)

# ============================================================
# Errors & statuses
# ============================================================


class MissingCredentials(RuntimeError):
    """No usable credentials found in the environment."""


class AuthChallengeRequired(RuntimeError):
    """Challenge/CAPTCHA appeared while running headless."""


class AuthStatus(str, Enum):
    SUCCESS = "success"
    ALREADY_LOGGED_IN = "already_logged_in"
    INVALID_CREDENTIALS = "invalid_credentials"
    EMAIL_EXISTS = "email_already_registered"
    CHALLENGE = "challenge_solved_manually"
    MFA_REQUIRED = "mfa_completed_manually"
    NO_FORM = "no_form_found"
    FAILED = "failed"


@dataclass
class AuthResult:
    status: AuthStatus
    message: str
    page: Page | None = None

    @property
    def ok(self) -> bool:
        return self.status in (
            AuthStatus.SUCCESS,
            AuthStatus.ALREADY_LOGGED_IN,
        )


# ============================================================
# Credentials
# ============================================================


def site_token(site: str | None) -> str:
    """'linkedin.com' / 'Wellfound' -> 'WELLFOUND' style env prefix."""
    raw = (site or "").strip()
    token = re.split(r"[.\- ]", raw)[0] if raw else ""
    return re.sub(r"[^A-Za-z0-9]", "", token).upper()


def resolve_credentials(site: str | None = None) -> tuple[str, str]:
    """
    Resolution order:
      1. {SITE}_EMAIL + {SITE}_PASSWORD   (per-site override)
      2. EMAIL + PASSWORD                 (.env defaults)

    Raises MissingCredentials with an actionable message when absent.
    Never logs values.
    """
    token = site_token(site)
    email = os.getenv(f"{token}_EMAIL", "") if token else ""
    password = os.getenv(f"{token}_PASSWORD", "") if token else ""

    email = email or os.getenv("EMAIL", "")
    password = password or os.getenv("PASSWORD", "")

    missing: list[str] = []
    if not email:
        missing.append("EMAIL")
    if not password:
        missing.append("PASSWORD")
    if missing:
        raise MissingCredentials(
            "Missing credential(s) in .env: "
            + ", ".join(missing)
            + (
                f" (or {token}_EMAIL/{token}_PASSWORD for this site)"
                if token
                else ""
            )
        )
    return email, password


# ============================================================
# Text signal classification (pure functions - unit-testable)
# ============================================================

LOGIN_TERMS = (
    "sign in",
    "signin",
    "sign-in",
    "log in",
    "login",
    "log-on",
    "welcome back",
    "forgot your password",
    "forgot password",
    "remember me",
)
SIGNUP_TERMS = (
    "sign up",
    "signup",
    "create account",
    "create an account",
    "create your account",
    "register",
    "registration",
    "join now",
    "get started",
    "new here",
)
MFA_TERMS = (
    "verification code",
    "verify your identity",
    "two-factor",
    "two step",
    "2fa",
    "one-time code",
    "one time code",
    "otp",
    "enter the code",
    "code sent to",
    "approve the request",
    "check your authenticator",
)
ERROR_TERMS = (
    "incorrect email or password",
    "incorrect username or password",
    "wrong email or password",
    "invalid email or password",
    "invalid username or password",
    "incorrect password",
    "wrong password",
    "invalid password",
    "invalid credentials",
    "couldn't find your account",
    "we couldn't find an account",
    "account not found",
    "too many attempts",
    "too many failed",
    "account locked",
    "temporarily locked",
    "password is required",
    "email is required",
    "enter a valid email",
    "this field is required",
)
SIGNUP_ERROR_TERMS = (
    "already registered",
    "already exists",
    "already in use",
    "already have an account",
    "account with this email",
    "email is taken",
    "username is taken",
    "password must",
    "password should",
    "password needs",
    "passwords do not match",
    "password doesn't match",
)
# These terms are evidence of a signed-in account, not generic page text.
# Site-specific adapters should provide stronger verification when possible.
AUTHENTICATED_TERMS = (
    "sign out",
    "signout",
    "log out",
    "logout",
    "manage your account",
    "account settings",
    "profile settings",
    "my profile",
)

# A pending verification step is NOT proof of authentication.
PENDING_AUTH_TERMS = (
    "check your inbox",
    "check your email",
    "verify your email",
    "confirm your email",
    "verify your account",
    "email verification",
    "almost there",
    "account activation",
)

# Kept for signup-flow compatibility, but excludes pending verification text.
SUCCESS_TERMS = AUTHENTICATED_TERMS + ("welcome back",)
LOGIN_PATH_MARKERS = (
    "/login",
    "/signin",
    "/sign-in",
    "/auth",
    "/session",
    "/account/login",
    "login.aspx",
    "/signin/",
)
CHALLENGE_URL_TERMS = (
    "captcha",
    "challenge",
    "checkpoint",
    "verify",
    "verification",
    "/challenge/",
)
CHALLENGE_TEXT_TERMS = (
    "prove you're human",
    "prove you are human",
    "are you a robot",
    "i'm not a robot",
    "im not a robot",
    "unusual activity",
    "security check",
    "verify it's you",
    "identity verification",
    "press & hold",
    "confirm you are human",
)


def _has_term(text: str, terms) -> str | None:
    """Return first matching term (lowercased text expected)."""
    lowered = (text or "").lower()
    for term in terms:
        if term in lowered:
            return term
    return None


def classify_intent(text: str, url: str = "") -> str:
    """
    Classify a page's likely intent from visible text + URL.

    Returns one of: "mfa", "signup", "login", "unknown".
    (Challenges are checked separately via detect_challenge_terms.)
    """
    term = _has_term(text, MFA_TERMS)
    if term:
        return "mfa"
    url_l = (url or "").lower()
    signup_hit = _has_term(text, SIGNUP_TERMS)
    login_hit = _has_term(text, LOGIN_TERMS)
    path_is_login = _has_term(url_l, LOGIN_PATH_MARKERS) is not None
    # A signup page usually also mentions "already have an account? log in";
    # weight explicit signup CTAs over generic login boilerplate.
    if signup_hit and (not login_hit or _count_hits(text, SIGNUP_TERMS) >= _count_hits(text, LOGIN_TERMS)):
        return "signup"
    if login_hit or path_is_login:
        return "login"
    return "unknown"


def _count_hits(text: str, terms) -> int:
    lowered = (text or "").lower()
    return sum(1 for t in terms if t in lowered)


def find_error_term(text: str, include_signup_errors: bool = False) -> str | None:
    term = _has_term(text, ERROR_TERMS)
    if term:
        return term
    if include_signup_errors:
        return _has_term(text, SIGNUP_ERROR_TERMS)
    return None


def detect_challenge_terms(text: str, url: str = "") -> str | None:
    return _has_term(text, CHALLENGE_TEXT_TERMS) or _has_term(
        (url or "").lower(), CHALLENGE_URL_TERMS
    )


def left_login_path(before: str, after: str) -> bool:
    """True when we moved off a login-ish URL onto something else."""
    b = (before or "").lower()
    a = (after or "").lower()
    if not a or a == b:
        return False
    was_login = _has_term(b, LOGIN_PATH_MARKERS) is not None
    now_login = _has_term(a, LOGIN_PATH_MARKERS) is not None
    return was_login and not now_login


# ============================================================
# Selector tables
# ============================================================

EMAIL_SELECTORS = (
    "input[type='email']",
    "input[autocomplete='email']",
    "input[autocomplete='username']",
    "input[name*='email' i]",
    "input[id*='email' i]",
    "input[placeholder*='email' i]",
    "input[aria-label*='email' i]",
    "input[name='session_key']",
)
USERNAME_SELECTORS = (
    "input[autocomplete='username']",
    "input[name*='user' i][type='text']",
    "input[id*='user' i][type='text']",
    "input[placeholder*='username' i]",
    "input[placeholder*='phone' i]",
    "input[name='session_key']",
    "input[type='tel'][name*='user' i]",
)
PASSWORD_SELECTOR = "input[type='password']:not([disabled]):not([readonly])"
NAME_SELECTORS = {
    "first": (
        "input[name*='first' i][name*='name' i]",
        "input[id*='first' i][id*='name' i]",
        "input[autocomplete='given-name']",
        "input[name='fname']",
        "input[name='firstName']",
    ),
    "last": (
        "input[name*='last' i][name*='name' i]",
        "input[id*='last' i][id*='name' i]",
        "input[autocomplete='family-name']",
        "input[name='lname']",
        "input[name='lastName']",
    ),
    "full": (
        "input[name='name']",
        "input[name*='full' i][name*='name' i]",
        "input[autocomplete='name']",
        "input[placeholder*='full name' i]",
    ),
}
SUBMIT_SELECTORS = (
    "button[type='submit']",
    "input[type='submit']",
    "button:not([type]) >> nth=0",
)
SUBMIT_TEXT_RE = re.compile(
    r"^(sign\s?in|log\s?in|login|continue|next|submit|get started|"
    r"create account|sign\s?up|register|join)$",
    re.I,
)
CHALLENGE_DOM_SELECTORS = (
    "iframe[src*='recaptcha']",
    "iframe[src*='hcaptcha']",
    "iframe[src*='turnstile']",
    "iframe[title*='challenge']",
    ".g-recaptcha",
    ".h-captcha",
    "[data-sitekey]",
    "#cf-chl-widget",
    "#challenge-form",
)
TERMS_CHECKBOX_RE = re.compile(
    r"term|condition|agreement|privacy|policy|i agree|consent", re.I
)


# ============================================================
# Engine
# ============================================================


class UniversalAuth:
    """Log in / sign up on any site inside an existing Playwright context."""

    def __init__(
        self,
        context,
        headless: bool = False,
        interactive: bool = True,
        max_retries: int = 3,
        screenshots_dir: str | Path = "screenshots/auth",
    ) -> None:
        self.context = context
        self.headless = headless
        self.interactive = interactive
        self.max_retries = max(1, max_retries)
        self.screenshots_dir = Path(screenshots_dir)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # Public API
    # --------------------------------------------------------

    def login(
        self,
        page: Page | None = None,
        url: str | None = None,
        site: str | None = None,
    ) -> AuthResult:
        """Log into a detected login form without guessing session success.

        Credentials are resolved only after a plausible login form has been
        found. Pages with no form are treated as already authenticated only if
        explicit signed-in UI evidence is present.
        """
        page = self._page(page)
        label = site or urlparse(url or page.url).netloc or "site"
        logger.info("[auth-universal] checking authentication state for %s", label)

        if url:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            except Exception as exc:
                logger.warning(
                    "[auth-universal] navigation failed for %s: %s",
                    label, type(exc).__name__,
                )
                return AuthResult(
                    AuthStatus.FAILED,
                    f"Could not navigate to the login page for {label}.",
                    page,
                )

        blocked = self._pre_flight_checks(page)
        if blocked:
            return blocked

        initial_text = self._visible_text(page)
        if classify_intent(initial_text, page.url) == "signup":
            return AuthResult(
                AuthStatus.NO_FORM,
                f"A signup page was detected for {label}; login was not attempted.",
                page,
            )

        frame, pw_field = self._find_password_anywhere(page)
        if frame is None:
            text = self._visible_text(page)
            if self._has_authenticated_session_evidence(page, text):
                return AuthResult(
                    AuthStatus.ALREADY_LOGGED_IN,
                    f"Explicit signed-in UI evidence found for {label}.",
                    page,
                )

            intent = classify_intent(text, page.url)
            if intent == "signup":
                return AuthResult(
                    AuthStatus.NO_FORM,
                    f"A signup page was detected for {label}; login was not attempted.",
                    page,
                )

            # A visible login link may expose a modal or multi-step login form.
            self._click_auth_link(page, prefer="login")
            frame, pw_field = self._find_login_form_anywhere(page)
            if frame is None:
                self._shot(page, f"{label}-no-login-form")
                return AuthResult(
                    AuthStatus.NO_FORM,
                    f"No verifiable login form or signed-in indicator found for {label}.",
                    page,
                )
        elif pw_field is None:
            # Defensive: the password finder must return a password field.
            return AuthResult(
                AuthStatus.NO_FORM,
                f"A login form could not be identified reliably for {label}.",
                page,
            )

        try:
            email, password = resolve_credentials(site)
        except MissingCredentials as exc:
            return AuthResult(AuthStatus.FAILED, str(exc), page)

        last = AuthResult(AuthStatus.FAILED, "Login was not attempted.", page)
        for attempt in range(1, self.max_retries + 1):
            logger.info(
                "[auth-universal] %s: attempt %s/%s",
                label, attempt, self.max_retries,
            )
            status_result = self._pre_flight_checks(page)
            if status_result:
                return status_result

            frame, pw_field = self._find_login_form_anywhere(page)
            if frame is None:
                if self._has_authenticated_session_evidence(page):
                    return AuthResult(
                        AuthStatus.ALREADY_LOGGED_IN,
                        f"Explicit signed-in UI evidence found for {label}.",
                        page,
                    )
                if self._click_auth_link(page, prefer="login"):
                    frame, pw_field = self._find_login_form_anywhere(page)
                if frame is None:
                    self._shot(page, f"{label}-no-form-{attempt}")
                    return AuthResult(
                        AuthStatus.NO_FORM,
                        f"No login form found on {label}.",
                        page,
                    )

            try:
                self._fill_login_flow(frame, pw_field, email, password)
                # A multi-step flow can replace the original identifier frame;
                # reacquire the current password field before submitting.
                current_frame, current_pw = self._find_password_anywhere(page)
                if current_frame is not None and current_pw is not None:
                    frame, pw_field = current_frame, current_pw
            except Exception as exc:
                log_exception(
                    logger,
                    f"[auth-universal] fill failed: {type(exc).__name__}: {exc}",
                    exc_info=True,
                )
                self._shot(page, f"{label}-fill-fail-{attempt}")
                last = AuthResult(
                    AuthStatus.FAILED,
                    f"Could not complete the detected login form ({type(exc).__name__}).",
                    page,
                )
                continue

            before_url = page.url
            try:
                self._submit(frame, pw_field)
            except Exception as exc:
                logger.warning(
                    "[auth-universal] submit failed for %s: %s",
                    label, type(exc).__name__,
                )
                last = AuthResult(
                    AuthStatus.FAILED,
                    f"Could not submit the login form for {label}.",
                    page,
                )
                continue

            try:
                page.wait_for_load_state("domcontentloaded", timeout=10_000)
            except Exception:
                # SPA logins need not cause a document navigation. Verification
                # below inspects the current state rather than assuming success.
                pass

            verdict = self._verify_after_login(page, before_url)
            if verdict.status in (
                AuthStatus.SUCCESS,
                AuthStatus.ALREADY_LOGGED_IN,
            ):
                logger.info("[auth-universal] %s: %s", label, verdict.message)
                return verdict
            last = verdict
            if verdict.status == AuthStatus.INVALID_CREDENTIALS and attempt >= 2:
                break

        self._shot(page, f"{label}-gave-up")
        return last

    def signup(
        self,
        page: Page | None = None,
        url: str | None = None,
        site: str | None = None,
        profile: dict | None = None,
    ) -> AuthResult:
        """
        Create an account on `site` using .env credentials.

        Name fields come from `profile` keys: first_name/last_name/name.
        If the site reports the email already exists, returns
        AuthStatus.EMAIL_EXISTS so the caller can fall back to login().
        """
        email, password = resolve_credentials(site)
        page = self._page(page)
        label = site or urlparse(url or page.url).netloc or "site"

        first = (profile or {}).get("first_name") or ""
        last = (profile or {}).get("last_name") or ""
        full = (profile or {}).get("name") or f"{first} {last}".strip()

        logger.info(f"[auth-universal] signing up on {label} ...")

        if url:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=45_000)
                page.wait_for_timeout(1500)
            except Exception as exc:
                logger.warning(f"[auth-universal] goto warning: {exc}")

        frame, pw_field = self._find_signup_form(page)
        if frame is None:
            if self._click_auth_link(page, prefer="signup"):
                page.wait_for_timeout(1500)
                frame, pw_field = self._find_signup_form(page)
        if frame is None:
            return AuthResult(
                AuthStatus.NO_FORM,
                f"No signup form found on {label}.",
                page,
            )

        blocked = self._pre_flight_checks(page)
        if blocked:
            return blocked

        try:
            self._fill_signup_form(frame, full=full, first=first, last=last,
                                   email=email, password=password)
        except Exception as exc:
            self._shot(page, f"{label}-signup-fill-fail")
            return AuthResult(AuthStatus.FAILED, f"Signup fill failed: {exc}", page)

        before_url = page.url
        self._submit(frame, pw_field)
        page.wait_for_timeout(random.randint(2500, 4000))

        return self._verify_after_signup(page, before_url, fallback_page_hint=url)

    # --------------------------------------------------------
    # Page plumbing
    # --------------------------------------------------------

    def _page(self, page: Page | None) -> Page:
        if page is not None:
            return page
        pages = list(getattr(self.context, "pages", []))
        return pages[0] if pages else self.context.new_page()

    @staticmethod
    def _visible_text(page_or_frame) -> str:
        try:
            body = page_or_frame.locator("body")
            if body.count() == 0:
                return ""
            text = body.first.inner_text(timeout=4000)
            return re.sub(r"\s+", " ", text)[:6000]
        except Exception:
            return ""

    def _frames(self, page: Page) -> list[Frame]:
        try:
            return [f for f in page.frames if f != page.main_frame] + [page.main_frame]
        except Exception:
            return [page.main_frame]

    def _first_visible(self, scope, selector: str, timeout_ms: int = 800) -> Locator | None:
        try:
            loc = scope.locator(selector)
            count = loc.count()
            for i in range(min(count, 8)):
                candidate = loc.nth(i)
                try:
                    if candidate.is_visible() and candidate.is_enabled():
                        return candidate
                except Exception:
                    continue
            if count == 0 and timeout_ms:
                # Give SPA-rendered forms one short grace period.
                try:
                    loc.first.wait_for(state="visible", timeout=timeout_ms * 4)
                    if loc.first.is_visible():
                        return loc.first
                except Exception:
                    pass
        except Exception:
            pass
        return None

    # --------------------------------------------------------
    # Detection
    # --------------------------------------------------------

    def _find_password_anywhere(self, page: Page) -> tuple[Frame | None, Locator | None]:
        for frame in self._frames(page):
            pw = self._first_visible(frame, PASSWORD_SELECTOR)
            if pw is not None:
                return frame, pw
        return None, None

    def _find_login_form_anywhere(
        self, page: Page
    ) -> tuple[Frame | None, Locator | None]:
        """Find password forms and identifier-only first steps.

        Identifier-only fields are accepted only when the visible page/URL
        looks like a login flow, avoiding accidental use of newsletter fields.
        """
        for frame in self._frames(page):
            pw = self._first_visible(frame, PASSWORD_SELECTOR)
            if pw is not None:
                return frame, pw

        intent = classify_intent(self._visible_text(page), page.url)
        if intent != "login":
            return None, None

        for frame in self._frames(page):
            identifier = self._find_email_like(frame)
            if identifier is not None:
                return frame, None
        return None, None

    @staticmethod
    def _has_authenticated_session_evidence(page: Page, text: str | None = None) -> bool:
        """Return True only for explicit, non-pending signed-in UI evidence."""
        try:
            visible = (text if text is not None else UniversalAuth._visible_text(page)).lower()
            url = (page.url or "").lower()
        except Exception:
            return False

        if detect_challenge_terms(visible, url):
            return False
        if _has_term(visible, PENDING_AUTH_TERMS):
            return False
        if _has_term(url, LOGIN_PATH_MARKERS):
            return False
        if _has_term(visible, ("please sign in", "please log in", "sign in to continue", "log in to continue")):
            return False
        return _has_term(visible, AUTHENTICATED_TERMS) is not None

    def _find_email_like(self, frame: Frame) -> Locator | None:
        for sel in EMAIL_SELECTORS:
            loc = self._first_visible(frame, sel)
            if loc is not None:
                return loc
        for sel in USERNAME_SELECTORS:
            loc = self._first_visible(frame, sel)
            if loc is not None:
                return loc
        return None

    def _find_signup_form(self, page: Page) -> tuple[Frame | None, Locator | None]:
        """A signup form = password fields plus (email or name) inputs."""
        for frame in self._frames(page):
            pws = frame.locator(PASSWORD_SELECTOR)
            try:
                pw_count = sum(
                    1
                    for i in range(pws.count())
                    if pws.nth(i).is_visible()
                )
            except Exception:
                pw_count = 0
            if pw_count == 0:
                continue
            has_identity = (
                self._first_visible(frame, ", ".join(EMAIL_SELECTORS)) is not None
                or any(
                    self._first_visible(frame, ", ".join(sels)) is not None
                    for sels in NAME_SELECTORS.values()
                )
            )
            if has_identity:
                pw = self._first_visible(frame, PASSWORD_SELECTOR)
                return frame, pw
        return None, None

    def _is_challenge(self, page: Page) -> bool:
        if detect_challenge_terms("", page.url):
            return True
        text = self._visible_text(page).lower()
        if detect_challenge_terms(text, ""):
            return True
        for sel in CHALLENGE_DOM_SELECTORS:
            try:
                if page.locator(sel).first.is_visible():
                    return True
            except Exception:
                continue
        return False

    def _looks_like_mfa(self, page: Page) -> bool:
        text = self._visible_text(page).lower()
        if _has_term(text, MFA_TERMS):
            return True
        # OTP-style numeric single input.
        otpish = page.locator(
            "input[inputmode='numeric'][maxlength='6'], "
            "input[autocomplete='one-time-code']"
        )
        try:
            return otpish.first.is_visible()
        except Exception:
            return False

    def _pre_flight_checks(self, page: Page) -> AuthResult | None:
        """Handle challenge/MFA walls before attempting to fill anything."""
        if self._is_challenge(page):
            self._shot(page, "challenge-detected")
            outcome = self._pause_for_human(
                "CAPTCHA/security challenge detected.",
                "Solve it in the browser window",
            )
            if outcome:
                return outcome
            page.wait_for_timeout(3000)
            if self._is_challenge(page):
                return AuthResult(AuthStatus.FAILED, "Challenge still present after manual resolution.", page)
        elif self._looks_like_mfa(page):
            self._shot(page, "mfa-detected")
            outcome = self._pause_for_human(
                "MFA/OTP verification detected.",
                "Enter the verification code in the browser",
            )
            if outcome:
                return outcome
            page.wait_for_timeout(3000)
            if self._looks_like_mfa(page):
                return AuthResult(AuthStatus.FAILED, "MFA still pending after manual resolution.", page)
        return None

    def _pause_for_human(self, headline: str, action: str) -> AuthResult | None:
        """Returns an AuthResult only when we cannot wait for the user."""
        if self.headless or not self.interactive:
            raise AuthChallengeRequired(
                f"{headline} Cannot proceed headless; run without --headless."
            )
        print(f"\n[auth-universal] {headline}")
        print(f"[auth-universal] {action}, then come back here.")
        try:
            input("[auth-universal] Press ENTER when done... ")
        except EOFError:
            return AuthResult(AuthStatus.FAILED, "No interactive terminal available.")
        return None

    # --------------------------------------------------------
    # Filling (humanized)
    # --------------------------------------------------------

    @staticmethod
    def _human_pause(lo: int = 180, hi: int = 550) -> None:
        time.sleep(random.uniform(lo / 1000, hi / 1000))

    def _type_like_human(self, locator: Locator, value: str) -> None:
        """Populate a field using standard Playwright input semantics.

        The legacy method name remains for call-site compatibility. It does
        not add randomized keystroke timing or attempt to disguise automation.
        """
        locator.fill(value, timeout=8_000)

    def _tick_checkbox_if_present(self, frame: Frame, pattern: re.Pattern) -> bool:
        boxes = frame.locator(
            "input[type='checkbox']:visible, [role='checkbox']:visible"
        )
        try:
            n = min(boxes.count(), 10)
        except Exception:
            return False
        for i in range(n):
            box = boxes.nth(i)
            try:
                if box.is_checked():
                    continue
                label_text = ""
                try:
                    label_text = box.evaluate(
                        "el => (el.labels?.[0]?.innerText || el.closest('label')?.innerText || '')"
                    )
                except Exception:
                    pass
                if not label_text:
                    try:
                        label_text = self._nearby_text(box)
                    except Exception:
                        label_text = ""
                if pattern.search(label_text or ""):
                    box.click(timeout=5_000)
                    self._human_pause()
                    return True
            except Exception:
                continue
        return False

    @staticmethod
    def _nearby_text(locator: Locator) -> str:
        try:
            return locator.evaluate(
                "el => (el.closest('label')?.innerText || el.parentElement?.innerText || '')"
            )
        except Exception:
            return ""

    def _tick_required_agreements(self, frame: Frame) -> None:
        """Never auto-accept legal terms, privacy policies, or consent.

        The method remains as a compatibility hook for existing signup code.
        If a site requires an agreement checkbox, leave it unchecked and let
        the operator make that decision in the visible browser.
        """
        return None

    def _fill_login_flow(
        self,
        frame: Frame,
        pw_field: Locator | None,
        email: str,
        password: str,
    ) -> None:
        """Fill a detected login form, including email-first login flows."""
        email_loc = self._find_email_like(frame)

        if email_loc is None and pw_field is not None and pw_field.is_visible():
            self._type_like_human(pw_field, password)
            self._tick_remember_me(frame)
            return

        if email_loc is None:
            raise RuntimeError("Neither identifier nor password field located.")

        self._type_like_human(email_loc, email)

        if pw_field is None or not pw_field.is_visible():
            if not self._click_next_step(frame):
                raise RuntimeError(
                    "Multi-step login: no Next/Continue control was found."
                )
            deadline = time.time() + 12
            while time.time() < deadline:
                frame_now, pw_now = self._find_password_anywhere(frame.page)
                if pw_now is not None:
                    frame = frame_now
                    pw_field = pw_now
                    break
                frame.page.wait_for_timeout(300)
            else:
                raise RuntimeError(
                    "Password field did not appear after identifier step."
                )

        self._type_like_human(pw_field, password)
        self._tick_remember_me(frame)

    def _tick_remember_me(self, frame: Frame) -> None:
        """Do not change account-persistence preferences automatically."""
        return None

    def _fill_signup_form(self, frame: Frame, full: str, first: str, last: str,
                          email: str, password: str) -> None:
        filled_any_name = False
        if first:
            for sel in NAME_SELECTORS["first"]:
                loc = self._first_visible(frame, sel)
                if loc is not None:
                    self._type_like_human(loc, first)
                    filled_any_name = True
                    break
        if last:
            for sel in NAME_SELECTORS["last"]:
                loc = self._first_visible(frame, sel)
                if loc is not None:
                    self._type_like_human(loc, last)
                    filled_any_name = True
                    break
        if not filled_any_name and full:
            for sel in NAME_SELECTORS["full"]:
                loc = self._first_visible(frame, sel)
                if loc is not None:
                    self._type_like_human(loc, full)
                    break

        email_loc = self._find_email_like(frame)
        if email_loc is not None:
            self._type_like_human(email_loc, email)

        pws = frame.locator(PASSWORD_SELECTOR)
        try:
            pw_count = pws.count()
        except Exception:
            pw_count = 1
        typed_first_pw = False
        for i in range(min(max(pw_count, 1), 4)):
            box = pws.nth(i)
            try:
                if not box.is_visible():
                    continue
            except Exception:
                continue
            self._type_like_human(box, password)
            if not typed_first_pw:
                typed_first_pw = True
                continue
            break  # second visible password box = confirm-password

        self._tick_required_agreements(frame)
        self._human_pause(300, 700)

    # --------------------------------------------------------
    # Buttons
    # --------------------------------------------------------

    def _submit_button(self, frame: Frame, pw_field: Locator | None) -> Locator | None:
        for sel in SUBMIT_SELECTORS:
            loc = self._first_visible(frame, sel)
            if loc is not None:
                return loc
        # Text-matched buttons near the password field's form.
        try:
            buttons = frame.locator("button, [role='button'], input[type='button'], a[href='#']")
            for i in range(min(buttons.count(), 40)):
                btn = buttons.nth(i)
                try:
                    if not btn.is_visible() or not btn.is_enabled():
                        continue
                    txt = re.sub(r"\s+", " ", (btn.inner_text() or "")).strip()
                    if SUBMIT_TEXT_RE.match(txt):
                        return btn
                except Exception:
                    continue
        except Exception:
            pass
        return None

    def _submit(self, frame: Frame, pw_field: Locator | None) -> None:
        btn = self._submit_button(frame, pw_field)
        try:
            if btn is not None:
                btn.scroll_into_view_if_needed(timeout=4_000)
                btn.click(timeout=10_000)
                return
        except Exception:
            pass
        # Fall back to pressing Enter in the form.
        try:
            target = pw_field or self._find_email_like(frame)
            if target is not None:
                target.press("Enter", timeout=5_000)
        except Exception as exc:
            raise RuntimeError(f"Could not submit auth form: {exc}") from exc

    def _click_next_step(self, frame: Frame) -> bool:
        """Click 'Next'/'Continue' on split-screen logins."""
        btn = frame.locator(
            "button:has-text('Next'), button:has-text('Continue'), "
            "[role='button']:has-text('Next'), [role='button']:has-text('Continue'), "
            "input[type='submit']"
        ).first
        try:
            if btn.is_visible() and btn.is_enabled():
                btn.click(timeout=6_000)
                return True
        except Exception:
            pass
        try:
            fallback = self._submit_button(frame, None)
            if fallback is not None:
                fallback.click(timeout=6_000)
                return True
        except Exception:
            pass
        return False

    def _click_auth_link(self, page: Page, prefer: str = "login") -> bool:
        """
        Click a navbar/footer 'Sign in' / 'Sign up' style link that leads
        to the auth form.
        """
        words = r"(log\s?in|sign\s?in)" if prefer == "login" else r"(sign\s?up|register|create\s?(an?\s?)?account|join)"
        links = page.locator("a, button, [role='button']")
        try:
            count = min(links.count(), 120)
        except Exception:
            return False
        for i in range(count):
            el = links.nth(i)
            try:
                if not el.is_visible():
                    continue
                txt = re.sub(r"\s+", " ", (el.inner_text() or "")).strip().lower()
            except Exception:
                continue
            if re.fullmatch(words, txt):
                try:
                    el.click(timeout=5_000)
                    page.wait_for_load_state("domcontentloaded", timeout=20_000)
                    page.wait_for_timeout(1000)
                    return True
                except Exception:
                    continue
        return False

    # --------------------------------------------------------
    # Verification
    # --------------------------------------------------------

    def _verify_after_login(self, page: Page, before_url: str) -> AuthResult:
        if self._is_challenge(page):
            outcome = self._pause_for_human(
                "Challenge appeared after submit.", "Resolve it in the browser"
            )
            if outcome:
                return outcome
            page.wait_for_timeout(3000)
            if self._is_challenge(page):
                return AuthResult(AuthStatus.FAILED, "Challenge still present after manual resolution.", page)
        if self._looks_like_mfa(page):
            outcome = self._pause_for_human(
                "MFA requested after submit.", "Complete it in the browser"
            )
            if outcome:
                return outcome
            page.wait_for_timeout(3000)
            if self._looks_like_mfa(page):
                return AuthResult(AuthStatus.FAILED, "MFA still pending after manual resolution.", page)

        text = self._visible_text(page)
        pending = _has_term(text, PENDING_AUTH_TERMS)
        if pending:
            self._shot(page, "login-pending-verification")
            return AuthResult(
                AuthStatus.FAILED,
                f"Login is pending a verification step ({pending}); manual action required.",
                page,
            )
        err = find_error_term(text)
        if err:
            self._shot(page, "login-error")
            return AuthResult(AuthStatus.INVALID_CREDENTIALS, f"Login error: '{err}'.", page)

        _, still_pw = self._find_password_anywhere(page)
        intent = classify_intent(text.lower(), page.url)

        if still_pw is not None and intent == "login":
            return AuthResult(AuthStatus.INVALID_CREDENTIALS,
                              "Form redisplayed without success signals.", page)

        if left_login_path(before_url, page.url):
            return AuthResult(AuthStatus.SUCCESS, "Redirected away from login.", page)

        success_hit = _has_term(text.lower(), AUTHENTICATED_TERMS)
        if success_hit or (still_pw is None and intent != "login"):
            return AuthResult(
                AuthStatus.SUCCESS,
                f"Auth form gone ({success_hit or 'no login markers remain'}).",
                page,
            )
        return AuthResult(AuthStatus.FAILED, "Outcome unclear after submit.", page)

    def _verify_after_signup(self, page: Page, before_url: str,
                             fallback_page_hint: str | None = None) -> AuthResult:
        if self._is_challenge(page):
            outcome = self._pause_for_human(
                "Challenge during signup.", "Solve it in the browser"
            )
            if outcome:
                return outcome
            page.wait_for_timeout(3000)
            if self._is_challenge(page):
                return AuthResult(AuthStatus.FAILED, "Challenge still present after manual resolution.", page)

        text = self._visible_text(page)
        pending = _has_term(text, PENDING_AUTH_TERMS)
        if pending:
            self._shot(page, "signup-pending-verification")
            return AuthResult(
                AuthStatus.FAILED,
                f"Signup is pending a verification step ({pending}); manual action required.",
                page,
            )
        err = find_error_term(text, include_signup_errors=True)
        if err and _has_term(err, SIGNUP_ERROR_TERMS):
            self._shot(page, "signup-email-exists")
            hint = fallback_page_hint or page.url
            return AuthResult(
                AuthStatus.EMAIL_EXISTS,
                f"Email appears registered ('{err}'). Try login() next. Context: {hint}",
                page,
            )
        if err:
            self._shot(page, "signup-error")
            return AuthResult(AuthStatus.FAILED, f"Signup error: '{err}'.", page)

        _, still_pw = self._find_password_anywhere(page)
        signup_markers_left = _has_term(text.lower(), SUCCESS_TERMS + SIGNUP_TERMS)
        if left_login_path(before_url, page.url) or (
            still_pw is None and signup_markers_left is None
        ):
            return AuthResult(AuthStatus.SUCCESS, "Account created (form gone / redirected).", page)
        if still_pw is None:
            return AuthResult(AuthStatus.SUCCESS, "Signup form no longer present.", page)
        self._shot(page, "signup-stuck")
        return AuthResult(AuthStatus.FAILED, "Signup form still present after submit.", page)

    # --------------------------------------------------------
    # Debug
    # --------------------------------------------------------

    def _shot(self, page: Page, name: str) -> None:
        safe = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        try:
            page.screenshot(path=str(self.screenshots_dir / f"{safe}.png"), full_page=True)
        except Exception:
            pass


# ============================================================
# Board integration helper
# ============================================================


def universal_login_fallback(context, page: Page, site: str,
                             headless: bool = False) -> AuthResult:
    """
    Drop-in rescue used by board adapters when their site-specific flow
    fails: runs the universal engine against whatever page is open.
    """
    engine = UniversalAuth(context, headless=headless)
    try:
        return engine.login(page=page, url=None, site=site)
    except MissingCredentials as exc:
        logger.warning(f"[auth-universal] fallback skipped: {exc}")
        return AuthResult(AuthStatus.FAILED, str(exc), page)
    except AuthChallengeRequired as exc:
        logger.warning(f"[auth-universal] {exc}")
        return AuthResult(AuthStatus.FAILED, str(exc), page)


def start_persistent_context(user_data_dir: str | Path = "data/browser_profile",
                             headless: bool = False):
    """
    DEPRECATED: This function is deprecated and now uses the MANDATORY
    Chrome profile. All browser operations must use the operator's main
    Chrome profile configured via JOBAGENT_BROWSER_USER_DATA_DIR and
    JOBAGENT_BROWSER_PROFILE_DIRECTORY.

    The user_data_dir and headless parameters are ignored - the mandatory
    profile configuration is always used.

    Returns (playwright, context); caller must stop/close both.
    """
    import warnings
    warnings.warn(
        "start_persistent_context() is deprecated. "
        "All browser operations must use the mandatory Chrome profile via "
        "apps.browser.manager.mandatory_browser_context(). "
        "This function will be removed.",
        DeprecationWarning,
        stacklevel=2,
    )
    from apps.browser import manager
    from playwright.sync_api import sync_playwright

    # Get mandatory profile configuration
    path, profile_directory, executable_path, channel = manager._get_mandatory_profile_config()

    # Validate not default Chrome directory
    if manager._is_default_chrome_user_data_dir(path):
        raise RuntimeError(
            "MANDATORY BROWSER PROFILE RESTRICTION VIOLATION: "
            "Chrome 136+ ignores remote debugging for its default "
            f"user-data directory ({path}); Playwright cannot attach. "
            "Configure a dedicated automation profile instead."
        )

    # Check if profile is in use
    if manager._chrome_profile_in_use(path):
        raise RuntimeError(
            "MANDATORY BROWSER PROFILE RESTRICTION VIOLATION: "
            "The selected Chrome profile appears to be in use "
            f"({path / 'SingletonLock'}). Close Chrome before launching "
            "JobAgent with this profile. Never switch profiles."
        )

    args_list: list[str] = [f"--profile-directory={profile_directory}"]
    if executable_path:
        args_list.append(f"--executable-path={executable_path}")

    pw = sync_playwright().start()
    launch_kwargs = {
        "user_data_dir": str(path),
        "headless": headless,
        "viewport": {"width": 1440, "height": 1000},
        "proxy": manager._mandatory_proxy().as_playwright(),
        "args": args_list,
    }
    if executable_path:
        launch_kwargs["executable_path"] = executable_path
    if channel:
        launch_kwargs["channel"] = channel

    context = pw.chromium.launch_persistent_context(**launch_kwargs)
    return pw, context
