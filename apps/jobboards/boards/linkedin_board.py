from __future__ import annotations

from typing import TYPE_CHECKING

import asyncio
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from django.db import close_old_connections
from playwright.sync_api import Page

from apps.applications.application import DeterministicApplicationAgent
from apps.applications.models import Application

from apps.authagent.auth_universal import (
    resolve_credentials,
    universal_login_fallback,
)

from apps.pacing.linkedin import (
    LinkedInProtectionError,
    check_linkedin_page,
)

from apps.external_applications.detector import (
    GOOGLE_FORMS,
    NONE,
    detect_application_provider,
)
from apps.external_applications.queue import (
    enqueue_external_application,
)

from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)

from apps.jobboards.search import stream_jobs
from apps.jobboards.rate_limit import SourceRateLimiter

from apps.core.logging import get_logger

logger = get_logger(__name__)

if TYPE_CHECKING:
    from apps.jobboards.search import KeywordScheduler


FEED_URL = "https://www.linkedin.com/feed/"
LOGIN_URL = "https://www.linkedin.com/login"
# Discovery entry point (documented workflow): the LinkedIn Jobs page.
JOBS_HOME_URL = "https://www.linkedin.com/jobs/"

CHALLENGE_MARKERS = (
    "checkpoint",
    "challenge",
    "captcha",
    "verify",
    "verification",
)

# URL fragments classifying a jobs-page navigation as NOT the logged-in
# jobs experience. Ordered: authwall/login/checkpoint first.
_AUTH_SESSION_URL_MARKERS = (
    "/authwall",
    "/login",
    "/uas/",
    "/checkpoint",
    "/challenge/",
)


@register_board
class LinkedInBoard(JobBoard):

    name = "linkedin"

    def __init__(self, ctx: BoardContext) -> None:
        super().__init__(ctx)

        self.external_applications = bool(
            ctx.search_config.get(
                "allow_external_applications",
                ctx.profile.get("allow_external_applications", False),
            )
        )
        self._rate_limiter: SourceRateLimiter | None = None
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

    # ========================================================
    # Jobs-page entry + session classification
    # ========================================================

    def _classify_jobs_session(
        self,
        page: Page,
    ) -> str:
        """Classify where the current page sits after a Jobs navigation.

        Detection only — never a bypass. Returns one of:
            AUTHENTICATED    on the LinkedIn jobs experience
            AUTHWALL         redirected to an auth wall
            LOGIN_REQUIRED   redirected to a login flow
            CHECKPOINT       security/verification interrupt
            UNKNOWN          anything else (caller decides, fail-closed)
        """

        try:
            url = (page.url or "").lower()
        except Exception:
            url = ""

        if "linkedin.com/jobs" in url:
            return "AUTHENTICATED"

        body_text = ""
        try:
            body_text = (
                page.locator("body")
                .inner_text(timeout=5_000)
                or ""
            )
        except Exception:
            pass

        try:
            signal = check_linkedin_page(
                url=url,
                text=body_text[:8_000],
            )

            if signal.event.value != "none":
                # A challenge URL is a verification interrupt (stop);
                # an authwall is an auth gate (also stop, but reported
                # distinctly in summaries).
                url_has_challenge = (
                    "checkpoint" in url or "/challenge/" in url
                )
                protection_events = {
                    "captcha": "CHECKPOINT",
                    "identity_verification": "CHECKPOINT",
                    "authentication_challenge": (
                        "CHECKPOINT"
                        if url_has_challenge
                        else "AUTHWALL"
                    ),
                    "login_challenge": (
                        "CHECKPOINT"
                        if "checkpoint" in url
                        else "LOGIN_REQUIRED"
                    ),
                    "account_restriction": "CHECKPOINT",
                    "suspicious_activity": "CHECKPOINT",
                    "easy_apply_pause": "CHECKPOINT",
                    "rate_limit": "RATE_LIMITED",
                    "http_429": "RATE_LIMITED",
                }

                return protection_events.get(
                    signal.event.value, "UNKNOWN"
                )

        except Exception:
            pass

        for marker in _AUTH_SESSION_URL_MARKERS:
            if marker in url:
                return (
                    "CHECKPOINT"
                    if "checkpoint" in url or "/challenge/" in url
                    else "LOGIN_REQUIRED"
                )

        return "UNKNOWN"

    def ensure_jobs_page(self) -> Page:
        """Open https://www.linkedin.com/jobs/ and reach a usable state.

        Raises ``LinkedInProtectionError`` for security interrupts so
        the worker pauses for manual resolution — detection only,
        never a bypass. Logged-out sessions fall back to the existing
        ``login()`` flow (persistent profile, universal auth engine).
        """

        if self.page is None:
            self.page = (
                self.ctx.context.pages[0]
                if self.ctx.context.pages
                else self.ctx.context.new_page()
            )

        page = self.page

        try:
            page.goto(
                JOBS_HOME_URL,
                wait_until="domcontentloaded",
                timeout=30_000,
            )
        except Exception as exc:
            print(
                "[linkedin] Jobs page navigation "
                f"warning: {type(exc).__name__}: {exc}"
            )

        try:
            page.wait_for_timeout(1_000)
        except Exception:
            pass

        state = self._classify_jobs_session(page)

        if state == "AUTHENTICATED":
            print(
                f"[linkedin] Jobs page ready: {page.url}"
            )
            return page

        if state in ("CHECKPOINT", "AUTHWALL", "RATE_LIMITED"):
            from apps.pacing.linkedin import LinkedInSignal, LinkedInEvent

            raise LinkedInProtectionError(
                LinkedInSignal(
                    event=(
                        LinkedInEvent.HTTP_429
                        if state == "RATE_LIMITED"
                        else LinkedInEvent.AUTHENTICATION_CHALLENGE
                    ),
                    matched_text=f"jobs-page:{state.lower()}",
                )
            )

        # UNKNOWN state and explicit login redirects: run the existing
        # authenticated login flow (persistent profile + universal
        # fallback) before retry classifications.
        self.login()

        state = self._classify_jobs_session(self.page)

        if state == "AUTHENTICATED":
            return self.page

        if state in ("CHECKPOINT", "AUTHWALL", "RATE_LIMITED"):
            from apps.pacing.linkedin import LinkedInSignal, LinkedInEvent

            raise LinkedInProtectionError(
                LinkedInSignal(
                    event=(
                        LinkedInEvent.HTTP_429
                        if state == "RATE_LIMITED"
                        else LinkedInEvent.AUTHENTICATION_CHALLENGE
                    ),
                    matched_text=f"jobs-page-after-login:{state.lower()}",
                )
            )

        print(
            "[linkedin] WARNING: Jobs page state "
            f"unexpected after login: {state}; "
            "search navigation may still proceed."
        )

        return self.page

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
        easy_apply_only: bool = False,
        max_jobs_per_company: int | None = None,
        max_jobs_to_discover: int | None = None,
        keyword_scheduler: "KeywordScheduler | None" = None,
        locations: list[str] | None = None,
        max_search_combinations_per_run: int | None = 40,
        rate_limiter: SourceRateLimiter | None = None,
        enrich_details: bool = False,
    ):
        # Discovery entry point: validate the session on the LinkedIn
        # Jobs page first (raising LinkedInProtectionError on security
        # interrupts), then fall back to the board's login flow when
        # no page exists yet.
        if self.page is None:
            self.login()

        self.ensure_jobs_page()

        self._rate_limiter = rate_limiter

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
            locations=locations,
            max_search_combinations_per_run=(
                max_search_combinations_per_run
            ),
            rate_limiter=rate_limiter,
            enrich_details=enrich_details,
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

        def record_application_429(response) -> None:
            if response.status != 429 or self._rate_limiter is None:
                return
            headers = getattr(response, "headers", {}) or {}
            retry_after = next(
                (
                    value
                    for key, value in headers.items()
                    if str(key).lower() == "retry-after"
                ),
                None,
            )
            self._rate_limiter.record_response(429, retry_after)

        listener_attached = False
        if self._rate_limiter is not None and hasattr(self.page, "on"):
            try:
                self.page.on("response", record_application_429)
                listener_attached = True
            except Exception:
                pass

        try:
            result = agent.run(job)
        finally:
            if listener_attached:
                try:
                    self.page.remove_listener(
                        "response",
                        record_application_429,
                    )
                except Exception:
                    pass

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

        self._maybe_enqueue_external_application(
            application=application,
            result=result,
        )

        return ApplyResult(
            status=result.status,
            note=result.note,
            application_url=result.application_url,
        )

    # ========================================================
    # External application middleware
    # ========================================================

    def _maybe_enqueue_external_application(
        self,
        *,
        application,
        result,
    ) -> None:
        """Detect external apply URLs and persist them for workers.

        This is intentionally minimal: persist-and-return. LinkedIn
        never waits on the Google Forms worker, and failures here
        never break the LinkedIn flow.
        """

        try:
            url = (getattr(result, "external_url", "") or "").strip()

            if not url:
                candidate = (
                    getattr(result, "application_url", "") or ""
                ).strip()
                if candidate and not _is_linkedin_host(candidate):
                    url = candidate

            if not url:
                return

            provider = detect_application_provider(url)

            if not provider or provider == NONE:
                return

            _metric_increment("external_urls_detected")

            if provider != GOOGLE_FORMS:
                logger.info(
                    f"[ExternalApp] External URL detected but no "
                    f"worker for provider={provider} "
                    f"job_id={application.id}"
                )
                return

            _metric_increment("google_forms_detected")

            created = self._run_db_operation(
                lambda: enqueue_external_application(
                    application_id=application.id,
                    application_url=url,
                    provider=GOOGLE_FORMS,
                )
            )

            if created is not None:
                _metric_increment("google_forms_queued")
                logger.info(
                    f"[ExternalApp] Google Form detected; queued "
                    f"job_id={application.id}"
                )
            else:
                logger.info(
                    f"[ExternalApp] Duplicate external URL skipped "
                    f"job_id={application.id}"
                )

        except Exception as exc:
            logger.warning(
                f"[ExternalApp] Middleware failed: "
                f"{type(exc).__name__}: {exc}"
            )


def _is_linkedin_host(url: str) -> bool:
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return True
    return (
        host == "linkedin.com"
        or host.endswith(".linkedin.com")
    )


def _metric_increment(name: str, value: int = 1) -> None:
    try:
        from apps.observability.metrics import get_metrics_collector

        get_metrics_collector().increment(name, value)
    except Exception:
        pass

