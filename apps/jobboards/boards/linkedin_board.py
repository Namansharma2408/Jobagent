from __future__ import annotations

from playwright.sync_api import Page

from apps.applications.application import DeterministicApplicationAgent

from apps.authagent.auth_universal import resolve_credentials, universal_login_fallback

from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)

from apps.jobboards.search import stream_jobs


FEED_URL = "https://www.linkedin.com/feed/"
LOGIN_URL = "https://www.linkedin.com/login"
CHALLENGE_MARKERS = ("checkpoint", "challenge", "captcha", "verify", "verification")


@register_board
class LinkedInBoard(JobBoard):

    name = "linkedin"

    def __init__(self, ctx: BoardContext) -> None:
        super().__init__(ctx)
        self.external_applications = ctx.profile.get(
            "allow_external_applications",
            False,
        )

    # ========================================================
    # Auth
    # ========================================================

    def _is_challenge(self, page: Page) -> bool:
        url = page.url.lower()
        return any(
            marker in url
            for marker in CHALLENGE_MARKERS
        )

    def _is_logged_in(self, page: Page) -> bool:
        try:
            page.goto(
                FEED_URL,
                wait_until="domcontentloaded",
                timeout=30_000,
            )
            page.wait_for_timeout(1000)
        except Exception:
            return False
        return (
            not self._is_challenge(page)
            and "/login" not in page.url.lower()
        )

    def login(self) -> Page:
        if self.page is None:
            self.page = (
                self.ctx.context.pages[0]
                if self.ctx.context.pages
                else self.ctx.context.new_page()
            )

        if self._is_logged_in(self.page):
            print("[linkedin] Session already active.")
            return self.page

        self.page.goto(
            LOGIN_URL,
            wait_until="domcontentloaded",
            timeout=30_000,
        )
        self.page.wait_for_timeout(1000)

        try:
            email, password = resolve_credentials("linkedin")
        except Exception as exc:
            raise RuntimeError(
                f"LinkedIn credentials unavailable: {exc}"
            ) from exc

        username = self.page.locator(
            "input[autocomplete='username']:visible, "
            "#username:visible, "
            "input[type='email']:visible"
        ).first
        password_input = self.page.locator(
            "input[type='password']:visible"
        ).first

        username.fill(email)
        password_input.fill(password)

        submit_btn = self.page.locator(
            "button[type='submit']:visible, "
            "button:text-is('Sign in'):visible"
        ).first

        try:
            submit_btn.click(timeout=15_000)
        except Exception:
            pass

        try:
            self.page.wait_for_load_state(
                "domcontentloaded",
                timeout=30_000,
            )
        except Exception:
            pass

        self.page.wait_for_timeout(1500)

        if not self._is_logged_in(self.page):
            print(
                "[linkedin] native flow failed; "
                "trying universal auth engine..."
            )
            fallback = universal_login_fallback(
                self.ctx.context,
                self.page,
                "linkedin",
                headless=self.ctx.headless,
            )
            if not fallback.ok:
                raise RuntimeError(
                    "LinkedIn login failed. "
                    "Resolve verification manually and retry."
                )
            if not self._is_logged_in(self.page):
                raise RuntimeError(
                    "LinkedIn login failed after "
                    "universal fallback."
                )

        print("[linkedin] Login successful.")
        return self.page

    # ========================================================
    # Search
    # ========================================================

    def stream_jobs(
        self,
        keywords: list[str],
        location: str,
        job_types: list[str] | None = None,
        min_salary: float = 0,
        max_pages_per_keyword: int = 3,
        experience_levels: list[str] | None = None,
        date_posted: str | None = None,
        workplace_types: list[str] | None = None,
        industries: list[str] | None = None,
        easy_apply_only: bool = False,
        max_jobs_per_company: int | None = None,
        max_jobs_to_discover: int | None = None,
        keyword_scheduler: 'KeywordScheduler | None' = None,
    ):
        if self.page is None:
            self.login()

        yield from stream_jobs(
            page=self.page,
            keywords=keywords,
            location=location,
            job_types=job_types or [],
            min_salary=min_salary,
            easy_apply_only=easy_apply_only,
            max_pages_per_keyword=max_pages_per_keyword,
            experience_levels=experience_levels,
            date_posted=date_posted,
            workplace_types=workplace_types,
            industries=industries,
            max_jobs_per_company=max_jobs_per_company,
            max_jobs_to_discover=max_jobs_to_discover,
            keyword_scheduler=keyword_scheduler,
        )

    # ========================================================
    # Apply
    # ========================================================

    def apply_to_job(self, job) -> ApplyResult:
        agent = DeterministicApplicationAgent(
            page=self.page,
            profile=self.ctx.profile,
            auto_submit=self.ctx.auto_submit,
            external_applications=self.external_applications,
            max_steps=self.ctx.max_agent_steps,
        )

        result = agent.run(job)

        return ApplyResult(
            status=result.status,
            note=result.note,
            application_url=result.application_url,
        )
