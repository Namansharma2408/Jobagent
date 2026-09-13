from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeoutError,
)


class BrowserActionError(RuntimeError):
    pass


class SecurityChallenge(BrowserActionError):
    pass


class SubmitBlocked(BrowserActionError):
    pass


@dataclass
class ExecutionResult:
    ok: bool
    message: str
    page_changed: bool = False


CHALLENGE_TERMS = (
    "captcha",
    "unusual activity",
    "verify it's you",
    "verification required",
    "security check",
    "checkpoint",
    "identity verification",
)


class BrowserExecutor:

    def __init__(
        self,
        page: Page,
        auto_submit: bool = False,
        allow_external: bool = False,
        screenshots_dir: str | Path = "screenshots",
    ) -> None:

        self.page = page
        self.auto_submit = auto_submit
        self.allow_external = allow_external

        self.screenshots_dir = Path(
            screenshots_dir
        )

        self.screenshots_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    # ---------------------------------------------------------
    # SECURITY
    # ---------------------------------------------------------

    def security_check(self) -> None:

        url = self.page.url.lower()

        if any(
            term in url
            for term in CHALLENGE_TERMS
        ):
            self._save_debug(
                "security-challenge"
            )

            raise SecurityChallenge(
                "Security challenge detected."
            )

        try:
            text = (
                self.page
                .locator("body")
                .inner_text()
                .lower()
            )
        except Exception:
            return

        if any(
            term in text
            for term in CHALLENGE_TERMS
        ):
            self._save_debug(
                "security-challenge"
            )

            raise SecurityChallenge(
                "Security challenge/CAPTCHA detected."
            )

    # ---------------------------------------------------------
    # EXECUTION
    # ---------------------------------------------------------

    def execute(
        self,
        action: dict,
        profile: dict,
    ) -> ExecutionResult:

        self.security_check()

        action_type = action["action"]

        target_id = action.get(
            "target_id"
        )

        value = action.get("value")

        if action_type == "click":
            return self._click(target_id)

        if action_type == "fill":
            return self._fill(
                target_id,
                value or "",
            )

        if action_type == "select":
            return self._select(
                target_id,
                value or "",
            )

        if action_type == "upload":
            path = (
                value
                or profile.get(
                    "resume_path",
                    "config/resume.pdf",
                )
            )

            return self._upload(
                target_id,
                path,
            )

        if action_type == "scroll":

            return self._scroll(
                action.get("value")
                or action.get("direction")
                or "down"
            )

        if action_type == "open_url":

            return self._open_url(
                action.get("url") or ""
            )

        if action_type == "back":

            self.page.go_back(
                wait_until="domcontentloaded",
                timeout=30_000,
            )

            self.page.wait_for_timeout(700)

            return ExecutionResult(
                True,
                "Navigated back.",
                True,
            )

        if action_type == "wait":

            milliseconds = int(
                action.get("milliseconds")
                or 1000
            )

            self.page.wait_for_timeout(
                milliseconds
            )

            return ExecutionResult(
                True,
                f"Waited {milliseconds}ms.",
            )

        if action_type == "submit":

            if not self.auto_submit:

                raise SubmitBlocked(
                    "Final submission is disabled. "
                    "Set auto_submit=true after "
                    "validating Easy Apply."
                )

            return self._submit(
                target_id
            )

        if action_type == "skip":

            return ExecutionResult(
                True,
                action.get("reason")
                or "Agent skipped job.",
            )

        if action_type == "done":

            return ExecutionResult(
                True,
                "Workflow complete.",
            )

        if action_type == "ask_user":
            # Terminal input is obsolete: the application HITL service
            # (apps.applications.services.request_user_answer + Telegram)
            # owns human input. Fail loudly so no caller silently blocks
            # on stdin in production.
            raise BrowserActionError(
                "ask_user must flow through the application HITL service "
                "(Telegram PendingUserQuestion), not terminal input."
            )

        raise BrowserActionError(
            f"Unsupported action: {action_type}"
        )

    # ---------------------------------------------------------
    # TARGET
    # ---------------------------------------------------------

    def _find_target(
        self,
        target_id: str | None,
    ):

        if not target_id:
            raise BrowserActionError(
                "Action requires target_id."
            )

        locator = self.page.locator(
            f"[data-agent-id='{target_id}']"
        ).first

        try:
            count = locator.count()
        except Exception as exc:
            raise BrowserActionError(
                f"Could not inspect target "
                f"{target_id}: {exc}"
            ) from exc

        if count == 0:

            raise BrowserActionError(
                f"Element {target_id} is no longer "
                "present. Re-observe."
            )

        if not locator.is_visible():

            raise BrowserActionError(
                f"Element {target_id} is not visible. "
                "Re-observe."
            )

        return locator

    # ---------------------------------------------------------
    # CLICK
    # ---------------------------------------------------------

    def _click(
        self,
        target_id: str | None,
    ) -> ExecutionResult:

        locator = self._find_target(
            target_id
        )

        before = set(
            self.page.context.pages
        )

        try:

            locator.scroll_into_view_if_needed(
                timeout=5000
            )

            locator.click(
                timeout=10_000
            )

        except Exception as exc:

            raise BrowserActionError(
                f"Click failed for {target_id}: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

        self.page.wait_for_timeout(900)

        new_pages = list(
            set(self.page.context.pages)
            - before
        )

        if new_pages:

            new_page = new_pages[-1]

            try:
                new_page.wait_for_load_state(
                    "domcontentloaded",
                    timeout=15_000,
                )
            except PlaywrightTimeoutError:
                pass

            new_page.wait_for_timeout(
                700
            )

            if not self.allow_external:

                host = urlparse(
                    new_page.url
                ).netloc.lower()

                if not self._is_linkedin_host(
                    host
                ):

                    try:
                        new_page.close()
                    except Exception:
                        pass

                    raise BrowserActionError(
                        "External application opened, "
                        "but Easy Apply-only mode is enabled."
                    )

            self.page = new_page

            return ExecutionResult(
                True,
                "Clicked target and switched page.",
                True,
            )

        if not self.allow_external:

            host = urlparse(
                self.page.url
            ).netloc.lower()

            if not self._is_linkedin_host(
                host
            ):

                raise BrowserActionError(
                    "External application opened, "
                    "but Easy Apply-only mode is enabled."
                )

        return ExecutionResult(
            True,
            f"Clicked {target_id}.",
            True,
        )

    # ---------------------------------------------------------
    # FILL
    # ---------------------------------------------------------

    def _fill(
        self,
        target_id: str | None,
        value: str,
    ) -> ExecutionResult:

        locator = self._find_target(
            target_id
        )

        try:

            locator.scroll_into_view_if_needed(
                timeout=5000
            )

            locator.fill(value)

        except Exception as exc:

            raise BrowserActionError(
                f"Fill failed for {target_id}: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

        return ExecutionResult(
            True,
            f"Filled {target_id}.",
        )

    # ---------------------------------------------------------
    # SELECT
    # ---------------------------------------------------------

    def _select(
        self,
        target_id: str | None,
        value: str,
    ) -> ExecutionResult:

        locator = self._find_target(
            target_id
        )

        try:

            locator.select_option(
                label=value
            )

        except Exception:

            try:

                locator.select_option(
                    value=value
                )

            except Exception as exc:

                raise BrowserActionError(
                    f"Select failed for {target_id}: "
                    f"{exc}"
                ) from exc

        return ExecutionResult(
            True,
            f"Selected {target_id}.",
        )

    # ---------------------------------------------------------
    # UPLOAD
    # ---------------------------------------------------------

    def _upload(
        self,
        target_id: str | None,
        path: str,
    ) -> ExecutionResult:

        locator = self._find_target(
            target_id
        )

        file_path = (
            Path(path)
            .expanduser()
            .resolve()
        )

        if not file_path.exists():

            raise BrowserActionError(
                f"Upload file does not exist: "
                f"{file_path}"
            )

        try:

            locator.set_input_files(
                str(file_path)
            )

        except Exception as exc:

            raise BrowserActionError(
                f"Upload failed for {target_id}: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

        return ExecutionResult(
            True,
            f"Uploaded file to {target_id}.",
        )

    # ---------------------------------------------------------
    # SCROLL
    # ---------------------------------------------------------

    def _scroll(
        self,
        direction: str | None,
    ) -> ExecutionResult:

        direction = (
            direction or "down"
        ).lower()

        if direction not in {
            "up",
            "down",
        }:
            direction = "down"

        delta = (
            -900
            if direction == "up"
            else 900
        )

        self.page.mouse.wheel(
            0,
            delta,
        )

        self.page.wait_for_timeout(
            700
        )

        return ExecutionResult(
            True,
            f"Scrolled {direction}.",
            True,
        )

    # ---------------------------------------------------------
    # URL
    # ---------------------------------------------------------

    def _open_url(
        self,
        url: str,
    ) -> ExecutionResult:

        if not url:

            raise BrowserActionError(
                "open_url requires a URL."
            )

        parsed = urlparse(url)

        if parsed.scheme not in {
            "http",
            "https",
        }:

            raise BrowserActionError(
                "Only http/https URLs are allowed."
            )

        host = (
            parsed.netloc
            .lower()
            .split(":")[0]
        )

        if not self.allow_external:

            if not self._is_linkedin_host(
                host
            ):

                raise BrowserActionError(
                    "External navigation is disabled "
                    "in Easy Apply-only mode."
                )

        self.page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=30_000,
        )

        self.page.wait_for_timeout(
            800
        )

        return ExecutionResult(
            True,
            f"Opened {url}",
            True,
        )

    # ---------------------------------------------------------
    # SUBMIT
    # ---------------------------------------------------------

    def _submit(
        self,
        target_id: str | None,
    ) -> ExecutionResult:

        if not target_id:

            raise BrowserActionError(
                "SUBMIT requires a live target_id."
            )

        self._save_debug(
            "before-submit"
        )

        locator = self._find_target(
            target_id
        )

        try:

            locator.scroll_into_view_if_needed(
                timeout=5000
            )

            locator.click(
                timeout=10_000
            )

        except Exception as exc:

            raise BrowserActionError(
                f"Final submission failed for "
                f"{target_id}: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

        self.page.wait_for_timeout(
            1500
        )

        return ExecutionResult(
            True,
            f"Final submission control "
            f"{target_id} was clicked.",
            True,
        )

    # ---------------------------------------------------------
    # HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _is_linkedin_host(
        host: str,
    ) -> bool:

        return (
            host == "linkedin.com"
            or host.endswith(
                ".linkedin.com"
            )
        )

    def _save_debug(
        self,
        name: str,
    ) -> None:

        try:

            self.page.screenshot(
                path=str(
                    self.screenshots_dir
                    / f"{name}.png"
                ),
                full_page=True,
            )

        except Exception:
            pass