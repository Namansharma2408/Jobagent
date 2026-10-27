from __future__ import annotations

import getpass
import os
from contextlib import ExitStack
from pathlib import Path

from playwright.sync_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError

from apps.core.logging import get_logger


logger = get_logger(__name__)

LOGIN_URL = "https://www.linkedin.com/login"
FEED_URL = "https://www.linkedin.com/feed/"
DEFAULT_PROFILE_DIR = Path("data/browser_profile")
CHALLENGE_MARKERS = ("checkpoint", "challenge", "captcha", "verify", "verification")


class LinkedInAuth:
    def __init__(self, user_data_dir: str | Path | None = None, headless: bool = False) -> None:
        # ``None`` means "use the application browser profile configured
        # in apps.browser.manager" (isolated JobAgent profile, or the
        # configured Chrome user-data root when JOBAGENT_BROWSER_USER_DATA_DIR
        # is set). An explicit different path remains a deliberate override.
        self.user_data_dir = Path(user_data_dir) if user_data_dir is not None else None
        self.headless = headless
        self._stack: ExitStack | None = None
        self.context: BrowserContext | None = None

    def start(self) -> BrowserContext:
        from apps.browser import manager

        self._stack = ExitStack()
        try:
            self.context = self._stack.enter_context(
                manager.application_context(
                    headless=self.headless,
                    profile_dir=self.user_data_dir,
                )
            )
        except Exception:
            self._stack.close()
            self._stack = None
            raise
        return self.context

    def stop(self) -> None:
        if self._stack is not None:
            self._stack.close()
            self._stack = None
        self.context = None

    @staticmethod
    def _is_challenge(page: Page) -> bool:
        url = page.url.lower()
        return any(marker in url for marker in CHALLENGE_MARKERS)

    def _is_logged_in(self, page: Page) -> bool:
        try:
            page.goto(FEED_URL, wait_until="domcontentloaded", timeout=30_000)
            page.wait_for_timeout(1000)
        except Exception:
            return False
        return not self._is_challenge(page) and "/login" not in page.url.lower()

    def _manual_challenge(self, page: Page) -> None:
        logger.warning("\n[auth] LinkedIn verification/challenge detected.")
        logger.warning("[auth] Resolve it manually in the browser.")
        input("[auth] Press ENTER when you are back on LinkedIn... ")

    def login(self, email: str | None = None, password: str | None = None) -> Page:
        if self.context is None:
            raise RuntimeError("Call auth.start() first.")
        page = self.context.pages[0] if self.context.pages else self.context.new_page()
        if self._is_logged_in(page):
            logger.info("[auth] Reusing existing session — already logged in.")
            return page

        page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=30_000)
        page.wait_for_timeout(1000)
        if self._is_challenge(page):
            self._manual_challenge(page)

        email = email or os.getenv("LINKEDIN_EMAIL") or input("LinkedIn email: ")
        password = password or os.getenv("LINKEDIN_PASSWORD") or getpass.getpass("LinkedIn password: ")
        username = page.locator("#username, input[name='session_key'], input[type='email']").first
        password_input = page.locator("#password, input[name='session_password'], input[type='password']").first
        try:
            username.wait_for(state="visible", timeout=10_000)
            password_input.wait_for(state="visible", timeout=10_000)
        except PlaywrightTimeoutError as exc:
            Path("screenshots").mkdir(exist_ok=True)
            page.screenshot(path="screenshots/auth-login-debug.png", full_page=True)
            raise RuntimeError(f"Login form not found. URL={page.url}.") from exc
        username.fill(email)
        password_input.fill(password)
        page.locator("button[type='submit']").first.click()
        try:
            page.wait_for_load_state("domcontentloaded", timeout=30_000)
        except PlaywrightTimeoutError:
            pass
        page.wait_for_timeout(1500)
        if self._is_challenge(page):
            self._manual_challenge(page)
        if not self._is_logged_in(page):
            raise RuntimeError("Login failed. Check credentials or resolve LinkedIn verification manually.")
        logger.info("[auth] Login successful — session saved.")
        return page
