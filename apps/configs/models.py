"""JobAgent configuration models.

These are managed Django models that replace the JSON file configuration.
They provide a single source of truth for JobAgent configuration.
"""

from __future__ import annotations

from django.db import models
from django.utils import timezone


#: Per-board overrides applied on top of the shared settings, keyed by
#: board name. A board may need different values from the shared ones:
#: Indeed, for example, answers a burst of requests with a challenge
#: page and therefore needs a human-scale cadence and a single page per
#: keyword. The operator may override any of these per board through
#: ``JobAgentConfig.board_overrides``.
DEFAULT_BOARD_OVERRIDES: dict = {
    "indeed": {
        "keywords": ["software development engineer"],
        # The Indeed account carries its own saved filters (date posted,
        # remote, job type, salary floor). Combined with a country
        # location those filters return a *rendered but empty* result
        # set — measured live, `l=India` gives "We didn't find any
        # results for this search" while `l=Remote` gives 16 result
        # cards. The location is therefore the remote area rather than
        # the country; the board still applies its own
        # remote-eligibility gate to every card.
        "location": "Remote",
        "locations": ["Remote"],
        "inter_job_delay_s": [20.0, 40.0],
        "max_pages_per_keyword": 1,
    },
}


def _merge_board_overrides(stored: dict | None) -> dict:
    """The effective per-board overrides: defaults, then the stored ones."""
    merged: dict = {}
    names = set(DEFAULT_BOARD_OVERRIDES) | set(stored or {})
    for name in names:
        default = DEFAULT_BOARD_OVERRIDES.get(name, {})
        override = (stored or {}).get(name) or {}
        if not isinstance(override, dict):
            override = {}
        merged[name] = {**default, **override}
    return merged


class JobAgentConfig(models.Model):
    """Singleton configuration model for JobAgent.

    Only one instance should exist. Use JobAgentConfig.get_config() to access.
    """

    class Meta:
        verbose_name = "JobAgent Configuration"
        verbose_name_plural = "JobAgent Configuration"

    # Search targets
    keywords = models.JSONField(default=list, help_text="Search keywords")
    location = models.CharField(max_length=255, default="India")
    locations = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Locations to search. Leave empty to use the legacy location. "
            "Only add regions where the candidate can legitimately work."
        ),
    )

    # Job filters
    job_types = models.JSONField(
        default=list,
        help_text="Employment types: Full-time, Part-time, Contract, Internship, Temporary",
    )
    min_salary = models.PositiveIntegerField(default=600000, help_text="Minimum salary in INR")
    easy_apply_only = models.BooleanField(default=True)
    allow_external_applications = models.BooleanField(default=False)

    # Experience level filters
    experience_levels = models.JSONField(
        default=list,
        help_text="Experience levels: internship, entry, associate, mid_senior, director, executive",
    )

    # Date posted filter
    date_posted = models.CharField(
        max_length=20,
        blank=True,
        default="week",
        help_text="Date posted: 24h, week, month, or empty for any time",
    )

    # Workplace type filters
    workplace_types = models.JSONField(
        default=list,
        help_text="Workplace types: remote, hybrid, on_site",
    )

    # Industry filters
    industries = models.JSONField(
        default=list,
        help_text="Industry codes: technology, software, internet, information_technology, computer_software",
    )

    # Discovery strategy
    max_pages_per_keyword = models.PositiveIntegerField(default=1)
    max_search_combinations_per_run = models.PositiveIntegerField(
        default=40,
        help_text="Maximum keyword × location searches in one run.",
    )
    max_jobs_per_company = models.PositiveIntegerField(default=3)
    max_jobs_to_discover = models.PositiveIntegerField(default=200)
    prioritize_easy_apply = models.BooleanField(default=True)
    skip_processed_jobs = models.BooleanField(default=True)
    only_unseen_jobs = models.BooleanField(
        default=True,
        help_text=(
            "When True, skip ANY job_id ever recorded in "
            "applied_jobs_tracking (any status: applied, failed, "
            "needs_review, ...). Only never-seen jobs are attempted. "
            "When False, retry jobs stuck in needs_review/failed."
        ),
    )

    # Application strategy
    auto_submit = models.BooleanField(default=True)
    max_applications_per_run = models.PositiveIntegerField(default=10)
    max_applications_per_day = models.PositiveIntegerField(default=50)
    max_applications_per_company = models.PositiveIntegerField(default=3)
    target_confirmed_applications = models.PositiveIntegerField(default=10)
    max_attempts_per_run = models.PositiveIntegerField(default=15)

    # Human-in-the-loop settings
    telegram_enabled = models.BooleanField(default=True)
    pause_on_unresolved_question = models.BooleanField(default=True)
    use_telegram_hitl = models.BooleanField(default=True)
    allow_ai_generated_answers = models.BooleanField(default=True)
    use_knowledge_base_answers = models.BooleanField(default=True)
    max_agent_steps_per_job = models.PositiveIntegerField(default=20)

    # Remote filter
    remote_only = models.BooleanField(default=True)

    # Per-board overrides
    board_overrides = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Per-board overrides applied on top of the shared settings, "
            "keyed by board name, e.g. "
            '{"indeed": {"keywords": ["backend developer"], '
            '"inter_job_delay_s": [20, 40], "max_pages_per_keyword": 1}}'
        ),
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"JobAgentConfig (updated {self.updated_at.strftime('%Y-%m-%d %H:%M')})"

    @classmethod
    def get_config(cls) -> "JobAgentConfig":
        """Get or create the singleton configuration."""
        config, _ = cls.objects.get_or_create(pk=1)
        return config

    def to_search_config_dict(self) -> dict:
        """Convert to the format expected by the search/runner code."""
        return {
            "keywords": self.keywords,
            "location": self.location,
            "locations": self.locations or [self.location],
            "job_types": self.job_types,
            "min_salary": self.min_salary,
            "easy_apply_only": self.easy_apply_only,
            "allow_external_applications": self.allow_external_applications,
            "auto_submit": self.auto_submit,
            "target_confirmed_applications": self.target_confirmed_applications,
            "max_attempts_per_run": self.max_attempts_per_run,
            "max_pages_per_keyword": self.max_pages_per_keyword,
            "max_search_combinations_per_run": (
                self.max_search_combinations_per_run
            ),
            "max_agent_steps_per_job": self.max_agent_steps_per_job,
            "experience_levels": self.experience_levels,
            "date_posted": self.date_posted or None,
            "workplace_types": self.workplace_types,
            "industries": self.industries,
            "max_jobs_per_company": self.max_jobs_per_company,
            "max_jobs_to_discover": self.max_jobs_to_discover,
            "skip_processed_jobs": self.skip_processed_jobs,
            "only_unseen_jobs": self.only_unseen_jobs,
            "confirmation_timeout_ms": 15000,
            "transition_timeout_ms": 8000,
            "llm_timeout_ms": 10000,
            "max_llm_calls_per_application": 5,
            "form_max_passes": 5,
            "job_open_timeout_ms": 30000,
            "dialog_open_timeout_ms": 5000,
            "inter_job_delay_s": [2.0, 5.0],
            "remote_only": self.remote_only,
            # Per-board overrides, merged with the code defaults.
            "board_overrides": _merge_board_overrides(self.board_overrides),
        }


class SearchKeyword(models.Model):
    """Individual search keyword with performance tracking."""

    keyword = models.CharField(max_length=255, unique=True)
    enabled = models.BooleanField(default=True)
    priority = models.IntegerField(default=0, help_text="Higher = more priority")
    last_used_at = models.DateTimeField(null=True, blank=True)
    times_used = models.PositiveIntegerField(default=0)
    new_jobs_found = models.PositiveIntegerField(default=0)
    duplicate_jobs_found = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-priority", "keyword"]
        verbose_name = "Search Keyword"
        verbose_name_plural = "Search Keywords"

    def __str__(self) -> str:
        status = "✓" if self.enabled else "✗"
        return f"{status} {self.keyword}"

    @property
    def unique_job_ratio(self) -> float:
        total = self.new_jobs_found + self.duplicate_jobs_found
        if total == 0:
            return 0.0
        return self.new_jobs_found / total


class AgentRun(models.Model):
    """Record of each JobAgent execution run."""

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        IDLE = "idle", "Idle"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        STOPPING = "stopping", "Stopping"

    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.IDLE, db_index=True
    )
    exit_code = models.IntegerField(null=True, blank=True)

    # Configuration snapshot at run start
    config_snapshot = models.JSONField(default=dict, blank=True)

    # Requested options
    requested_boards = models.JSONField(default=list, help_text="Boards requested for this run")
    headless = models.BooleanField(default=False)
    auto_submit = models.BooleanField(default=True)
    career_pages_enabled = models.BooleanField(default=False)
    career_url = models.URLField(blank=True, default="")
    outreach_enabled = models.BooleanField(default=False)

    # Counters
    applications_attempted = models.PositiveIntegerField(default=0)
    applications_submitted = models.PositiveIntegerField(default=0)
    applications_failed = models.PositiveIntegerField(default=0)
    jobs_discovered = models.PositiveIntegerField(default=0)
    jobs_skipped = models.PositiveIntegerField(default=0)
    questions_waiting = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)

    # Log file
    log_file = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "Agent Run"
        verbose_name_plural = "Agent Runs"

    def __str__(self) -> str:
        return f"Run #{self.pk} ({self.status}) - {self.started_at.strftime('%Y-%m-%d %H:%M')}"

    @property
    def duration_seconds(self) -> float | None:
        if self.finished_at:
            return (self.finished_at - self.started_at).total_seconds()
        if self.status == self.Status.RUNNING:
            return (timezone.now() - self.started_at).total_seconds()
        return None

    @property
    def is_running(self) -> bool:
        return self.status == self.Status.RUNNING


class SearchRunStat(models.Model):
    """Search telemetry per keyword per run."""

    run = models.ForeignKey(
        AgentRun,
        on_delete=models.CASCADE,
        related_name="search_stats",
    )
    keyword = models.CharField(max_length=255, db_index=True)

    raw_count = models.PositiveIntegerField(default=0)
    new_count = models.PositiveIntegerField(default=0)
    duplicate_count = models.PositiveIntegerField(default=0)
    unique_companies = models.PositiveIntegerField(default=0)
    easy_apply_count = models.PositiveIntegerField(default=0)
    rejected_non_remote = models.PositiveIntegerField(default=0)
    capped_by_company = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Search Statistic"
        verbose_name_plural = "Search Statistics"
        unique_together = ["run", "keyword"]

    def __str__(self) -> str:
        return f"{self.run} - {self.keyword} (new: {self.new_count}, dup: {self.duplicate_count})"

    @property
    def unique_job_ratio(self) -> float:
        if self.raw_count == 0:
            return 0.0
        return self.new_count / self.raw_count


class ProcessedJob(models.Model):
    """Persistent record of processed job IDs to avoid re-processing."""

    class Status(models.TextChoices):
        DISCOVERED = "discovered", "Discovered"
        SKIPPED = "skipped", "Skipped"
        APPLIED = "applied", "Applied"
        FAILED = "failed", "Failed"
        WAITING_FOR_USER = "waiting_for_user", "Waiting for User"
        SECURITY_CHALLENGE = "security_challenge", "Security Challenge"
        UNAVAILABLE = "unavailable", "Unavailable"

    job_id = models.CharField(max_length=100, db_index=True)
    board = models.CharField(max_length=50, db_index=True, default="linkedin")
    title = models.CharField(max_length=255, blank=True, default="")
    company = models.CharField(max_length=255, blank=True, default="", db_index=True)
    url = models.TextField(blank=True, default="")
    search_keyword = models.CharField(max_length=255, blank=True, default="", db_index=True)

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DISCOVERED,
        db_index=True,
    )

    first_seen_at = models.DateTimeField(auto_now_add=True, db_index=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    applied_at = models.DateTimeField(null=True, blank=True)

    # Link to application if created
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_jobs",
    )

    class Meta:
        ordering = ["-first_seen_at"]
        verbose_name = "Processed Job"
        verbose_name_plural = "Processed Jobs"
        constraints = [
            models.UniqueConstraint(
                fields=["board", "job_id"],
                name="unique_board_job_id",
            )
        ]

    def __str__(self) -> str:
        return f"{self.board}:{self.job_id} - {self.title[:60]}"


class AgentError(models.Model):
    """Operational errors and failures for debugging."""

    class Severity(models.TextChoices):
        INFO = "info", "Info"
        WARNING = "warning", "Warning"
        ERROR = "error", "Error"
        CRITICAL = "critical", "Critical"

    run = models.ForeignKey(
        AgentRun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="errors",
    )
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    component = models.CharField(max_length=100, db_index=True)
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.ERROR,
        db_index=True,
    )
    exception_type = models.CharField(max_length=255, blank=True, default="")
    message = models.TextField()
    stacktrace = models.TextField(blank=True, default="")

    # Context
    job_id = models.CharField(max_length=100, blank=True, default="", db_index=True)
    company = models.CharField(max_length=255, blank=True, default="", db_index=True)
    title = models.CharField(max_length=255, blank=True, default="")
    url = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "Agent Error"
        verbose_name_plural = "Agent Errors"

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.component} - {self.message[:80]}"


class CareerPage(models.Model):
    """Company career page URLs for direct application."""

    url = models.URLField(unique=True)
    comment = models.TextField(blank=True, default="")
    enabled = models.BooleanField(default=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_job_found_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Career Page"
        verbose_name_plural = "Career Pages"

    def __str__(self) -> str:
        return self.url


# Phase 2/5: timeout accessors with safe defaults so automation code
# never hardcodes timeouts that drift from configuration.
DEFAULT_CONFIRMATION_TIMEOUT_MS = 15000
DEFAULT_TRANSITION_TIMEOUT_MS = 8000
DEFAULT_DIALOG_OPEN_TIMEOUT_MS = 5000


def _search_config_value(key: str, default: int) -> int:
    try:
        from apps.configs.services import get_search_config

        cfg = get_search_config()
        value = int((cfg or {}).get(key, default))
        return value if value > 0 else default
    except Exception:
        return default


def get_confirmation_timeout_ms() -> int:
    return _search_config_value(
        "confirmation_timeout_ms", DEFAULT_CONFIRMATION_TIMEOUT_MS
    )


def get_transition_timeout_ms() -> int:
    return _search_config_value(
        "transition_timeout_ms", DEFAULT_TRANSITION_TIMEOUT_MS
    )


def get_dialog_open_timeout_ms() -> int:
    return _search_config_value(
        "dialog_open_timeout_ms", DEFAULT_DIALOG_OPEN_TIMEOUT_MS
    )
