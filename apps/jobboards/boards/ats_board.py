from __future__ import annotations

from playwright.sync_api import Page

from apps.applications.application import DeterministicApplicationAgent

from apps.jobboards.boards.ats import stream_ats_jobs
from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)


@register_board
class ATSBoard(JobBoard):
    """
    Job discovery from verified public ATS board APIs
    (Greenhouse, Lever, Ashby, Workable) of top software
    companies. Applications run through the standard
    deterministic agent on the live job page.
    """

    name = "ats"

    def __init__(self, ctx: BoardContext) -> None:
        super().__init__(ctx)
        self.external_applications = ctx.profile.get(
            "allow_external_applications",
            False,
        )

    # ========================================================
    # Auth
    # ========================================================

    def login(self) -> Page:
        """
        ATS boards need no authentication. A page is still
        required for the application agent.
        """

        if self.page is None:
            self.page = (
                self.ctx.context.new_page()
            )

        return self.page

    # ========================================================
    # Discovery
    # ========================================================

    def stream_jobs(
        self,
        keywords=None,
        location=None,
        job_types=None,
        min_salary=0,
        max_pages_per_keyword=3,
    ):
        yield from stream_ats_jobs()

    # ========================================================
    # Application
    # ========================================================

    def apply_to_job(self, job) -> ApplyResult:
        agent = DeterministicApplicationAgent(
            page=self.page,
            profile=self.ctx.profile,
            auto_submit=self.ctx.auto_submit,
            external_applications=(
                self.external_applications
            ),
            max_steps=self.ctx.max_agent_steps,
            send_hitl_notifications=not self.ctx.dry_run,
        )

        result = agent.run(job)

        return ApplyResult(
            status=result.status,
            note=result.note,
            application_url=result.application_url,
        )
