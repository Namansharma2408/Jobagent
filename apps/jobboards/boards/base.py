from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Iterator

from playwright.sync_api import Page

from apps.jobboards.search import JobCard


@dataclass
class BoardContext:
    """
    Everything a job board needs to operate.

    A single persistent browser context is shared across boards.
    Runtime job-search configuration comes from Django Admin.
    """

    context: Any
    profile: dict[str, Any]
    search_config: dict[str, Any] = field(default_factory=dict)
    headless: bool = False
    auto_submit: bool = False
    max_agent_steps: int = 15
    dry_run: bool = False
    
    
@dataclass
class ApplyResult:
    status: str
    note: str = ""
    application_url: str = ""


class JobBoard(ABC):
    """
    Contract every job board adapter must fulfil.

    Lifecycle:

        board = GlassdoorBoard(ctx)
        board.login()
        for job in board.stream_jobs(keywords=..., location=...):
            result = board.apply_to_job(job)

    Boards that do not require authentication should make login()
    a no-op that still returns a usable page.
    """

    name: str = "base"

    def __init__(self, ctx: BoardContext) -> None:
        self.ctx = ctx
        self.page: Page | None = None

    @abstractmethod
    def login(self) -> Page:
        """Ensure we are authenticated (if needed) and return a ready Page."""

    @abstractmethod
    def stream_jobs(
        self,
        keywords: list[str],
        location: str,
        job_types: list[str] | None = None,
        min_salary: float = 0,
        max_pages_per_keyword: int = 3,
        **kwargs,
    ) -> Iterator[JobCard]:
        """Yield JobCard objects as they are discovered.

        Boards accept the subset of search options they support;
        callers filter kwargs per board (see main._filter_stream_kwargs).
        LinkedIn additionally supports: experience_levels,
        date_posted, workplace_types, industries, easy_apply_only,
        max_jobs_per_company, max_jobs_to_discover.
        """

    @abstractmethod
    def apply_to_job(self, job: JobCard) -> ApplyResult:
        """Attempt to apply to a single job and report the outcome."""

    def stop(self) -> None:
        if self.page:
            try:
                self.page.close()
            except Exception:
                pass
            self.page = None


BOARD_REGISTRY: dict[str, type[JobBoard]] = {}


def register_board(cls: type[JobBoard]) -> type[JobBoard]:
    BOARD_REGISTRY[cls.name] = cls
    return cls


def get_board(name: str) -> type[JobBoard]:
    if name not in BOARD_REGISTRY:
        raise KeyError(
            f"Unknown board '{name}'. "
            f"Available: {sorted(BOARD_REGISTRY)}"
        )
    return BOARD_REGISTRY[name]
