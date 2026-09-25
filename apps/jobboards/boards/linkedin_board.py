from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from django.db import close_old_connections
from playwright.sync_api import Page

from apps.applications.application import DeterministicApplicationAgent
from apps.applications.models import Application

from apps.authagent.auth_universal import (
    resolve_credentials,
    universal_login_fallback,
)

from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)

from apps.jobboards.search import stream_jobs


FEED_URL = "https://www.linkedin.com/feed/"
LOGIN_URL = "https://www.linkedin.com/login"

CHALLENGE_MARKERS = (
    "checkpoint",
    "challenge",
    "captcha",
    "verify",
    "verification",
)


@register_board
class LinkedInBoard(JobBoard):

    name = "linkedin"

    def __init__(self, ctx: BoardContext) -> None:
        super().__init__(ctx)

        self.external_applications = bool(
            ctx.search_config.get(
                "allow_external_applications",
                False,
            )
        )
    # ========================================================
    # Safe synchronous DB execution
    # ========================================================

    def _run_db_operation(self, func):
        """Run synchronous Django ORM safely.

        The JobAgent is synchronous, but Django may be invoked while an
        asyncio event loop is active on the main thread. In that case,
        move the ORM operation to a worker thread.
        """

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop is None or not loop.is_running():
            return func()

        print(
            "[linkedin] Active asyncio event loop detected; "
            "running Application DB operation in worker thread."
        )

        def worker():
            close_old_connections()

            try:
                return func()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="linkedin-db",
        ) as pool:
            future = pool.submit(worker)
            return future.result()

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
            print(
                "[linkedin] Session already active."
            )

            return self.page

        self.page.goto(
            LOGIN_URL,
            wait_until="domcontentloaded",
            timeout=30_000,
        )

        self.page.wait_for_timeout(1000)

        try:
            email, password = resolve_credentials(
                "linkedin"
            )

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
            submit_btn.click(
                timeout=15_000
            )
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

        print(
            "[linkedin] Login successful."
        )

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
        max_pages_per_keyword: int = 1,
        remote_only: bool = True,
        experience_levels: list[str] | None = None,
        date_posted: str | None = None,
        workplace_types: list[str] | None = None,
        industries: list[str] | None = None,
        easy_apply_only: bool = True,
        max_jobs_per_company: int | None = None,
        max_jobs_to_discover: int | None = None,
        keyword_scheduler: "KeywordScheduler | None" = None,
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
            remote_only=remote_only,
            experience_levels=experience_levels,
            date_posted=date_posted,
            workplace_types=workplace_types,
            industries=industries,
            max_jobs_per_company=max_jobs_per_company,
            max_jobs_to_discover=max_jobs_to_discover,
            keyword_scheduler=keyword_scheduler,
        )
    # ========================================================
    # Application DB record
    # ========================================================

    def _get_or_create_application_db(
        self,
        job,
    ) -> Application:
        """Pure synchronous implementation of Application lookup/creation."""

        job_url = (
            getattr(job, "url", None)
            or ""
        ).strip()

        if not job_url:
            raise ValueError(
                "Cannot create Application record: "
                "job URL is empty."
            )

        company = (
            getattr(job, "company", None)
            or ""
        ).strip()

        role = (
            getattr(job, "title", None)
            or ""
        ).strip()

        location = (
            getattr(job, "location", None)
            or ""
        ).strip()

        job_description = (
            getattr(job, "job_description", None)
            or ""
        ).strip()

        # ----------------------------------------------------
        # Reuse existing Application record for the same URL.
        # ----------------------------------------------------

        application = (
            Application.objects
            .filter(url=job_url)
            .order_by("id")
            .first()
        )

        if application is not None:

            changed_fields: list[str] = []

            if company and application.company != company:
                application.company = company
                changed_fields.append("company")

            if role and application.role != role:
                application.role = role
                changed_fields.append("role")

            if location and application.location != location:
                application.location = location
                changed_fields.append("location")

            if (
                job_description
                and application.job_description != job_description
            ):
                application.job_description = job_description
                changed_fields.append("job_description")

            if changed_fields:
                changed_fields.append("updated_at")

                application.save(
                    update_fields=changed_fields
                )

            return application

        # ----------------------------------------------------
        # Create new Application row.
        # ----------------------------------------------------

        application = Application.objects.create(
            company=company or None,
            role=role or None,
            location=location or None,
            url=job_url,
            job_description=job_description or None,
            status="discovered",
            metadata_json="{}",
        )

        return application

    def _get_or_create_application(
        self,
        job,
    ) -> Application:
        """Safely get/create Application from any execution context."""

        return self._run_db_operation(
            lambda: self._get_or_create_application_db(job)
        )

    # ========================================================
    # Apply
    # ========================================================

    def apply_to_job(
        self,
        job,
    ) -> ApplyResult:

        print(
            "[linkedin] Preparing Application record..."
        )

        # IMPORTANT:
        # This now happens through _run_db_operation(), so Django ORM
        # is never executed directly inside the active asyncio context.
        application = self._get_or_create_application(
            job
        )

        print(
            "[linkedin] Application record: "
            f"id={application.id} "
            f"company={application.company!r} "
            f"role={application.role!r}"
        )

        # ----------------------------------------------------
        # IMPORTANT:
        # Pass the INTEGER Django Application.id to the agent.
        # ----------------------------------------------------

        agent = DeterministicApplicationAgent(
            page=self.page,
            profile=self.ctx.profile,
            auto_submit=self.ctx.auto_submit,
            external_applications=self.external_applications,
            max_steps=self.ctx.max_agent_steps,
            application_id=application.id,
            send_hitl_notifications=not self.ctx.dry_run,
        )

        print(
            "[linkedin] Starting application agent..."
        )

        result = agent.run(job)

        # ----------------------------------------------------
        # Synchronize Application status.
        # ----------------------------------------------------

        def update_status():

            try:

                if result.status == "applied":
                    application.status = "applied"

                elif result.status in (
                    "needs_review",
                    "ready_to_submit",
                ):
                    application.status = "waiting_for_user"

                elif result.status == "security_challenge":
                    application.status = "blocked"

                elif result.status in (
                    "skipped",
                    "skipped_external",
                    "external_application",
                ):
                    application.status = "skipped"

                elif result.status == "rejected_non_remote":
                    application.status = "rejected_non_remote"

                elif result.status == "unavailable":
                    application.status = "unavailable"

                else:
                    application.status = "failed"

                application.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

            except Exception as exc:

                print(
                    "[linkedin] Warning: could not update "
                    f"Application status: "
                    f"{type(exc).__name__}: {exc}"
                )

        self._run_db_operation(
            update_status
        )

        return ApplyResult(
            status=result.status,
            note=result.note,
            application_url=result.application_url,
        )