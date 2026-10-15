"""Discovery domain models: the database contract consumed by the
application worker."""

from __future__ import annotations

from django.db import models

from apps.pacing.state_machine import ApplicationState

STATUS_CHOICES = [(state.value, state.value) for state in ApplicationState]


class DiscoveredJob(models.Model):
    """Canonical job record. Written by discovery, claimed by
    the application worker."""

    class Meta:
        db_table = "discovered_jobs"
        indexes = [
            models.Index(fields=["status", "score"]),
            models.Index(fields=["provider", "external_job_id"]),
            models.Index(fields=["claim_expires_at"]),
            models.Index(fields=["first_seen_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "external_job_id"],
                name="uq_discoveredjob_provider_external_id",
            ),
            models.UniqueConstraint(
                fields=["provider", "canonical_url"],
                name="uq_discoveredjob_provider_canonical_url",
            ),
        ]

    provider = models.CharField(max_length=40, db_index=True)
    external_job_id = models.CharField(
        max_length=120, null=True, blank=True, db_index=True
    )
    canonical_url = models.TextField()
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    location = models.CharField(max_length=255, null=True, blank=True)
    remote = models.BooleanField(null=True, blank=True)
    employment_type = models.CharField(max_length=60, null=True, blank=True)
    salary_min = models.FloatField(null=True, blank=True)
    salary_max = models.FloatField(null=True, blank=True)
    currency = models.CharField(max_length=10, null=True, blank=True)
    skills = models.JSONField(default=list)
    score = models.FloatField(default=0.0, db_index=True)
    status = models.CharField(
        max_length=40, default=ApplicationState.DISCOVERED.value, db_index=True
    )
    application_url = models.TextField(null=True, blank=True)
    application_provider = models.CharField(
        max_length=40, null=True, blank=True
    )
    source_metadata = models.JSONField(default=dict)
    content_hash = models.CharField(max_length=64, null=True, blank=True)
    parser_version = models.CharField(max_length=40, default="v1")
    schema_version = models.PositiveIntegerField(default=1)
    claimed_by = models.CharField(max_length=80, null=True, blank=True)
    claimed_at = models.DateTimeField(null=True, blank=True)
    claim_expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    submission_unknown = models.BooleanField(
        default=False,
        help_text="Set when a submission outcome could not be verified; "
        "claim recovery must never resurrect or resubmit such jobs.",
    )
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    last_fetched_at = models.DateTimeField(null=True, blank=True)
    last_verified_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.provider}:{self.canonical_url}"


class JobSnapshot(models.Model):
    """Immutable raw discovery snapshot for debugging."""

    class Meta:
        db_table = "job_snapshots"
        indexes = [models.Index(fields=["job", "source_timestamp"])]

    job = models.ForeignKey(
        DiscoveredJob,
        on_delete=models.CASCADE,
        related_name="snapshots",
    )
    raw_title = models.CharField(max_length=255, null=True, blank=True)
    raw_company = models.CharField(max_length=255, null=True, blank=True)
    raw_description = models.TextField(null=True, blank=True)
    raw_location = models.CharField(max_length=255, null=True, blank=True)
    raw_url = models.TextField()
    raw_metadata = models.JSONField(default=dict)
    source_timestamp = models.DateTimeField()
    parser_version = models.CharField(max_length=40, default="v1")


class DiscoveryRun(models.Model):
    class Meta:
        db_table = "discovery_runs"

    run_id = models.CharField(max_length=60, unique=True)
    provider = models.CharField(max_length=40, null=True, blank=True)
    query = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, default="RUNNING")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    searches_attempted = models.PositiveIntegerField(default=0)
    candidates = models.PositiveIntegerField(default=0)
    unique_jobs = models.PositiveIntegerField(default=0)
    duplicates = models.PositiveIntegerField(default=0)
    filtered = models.PositiveIntegerField(default=0)
    ready = models.PositiveIntegerField(default=0)
    failures = models.PositiveIntegerField(default=0)


class JobDiscoverySource(models.Model):
    """Provenance: which query/run discovered this job."""

    class Meta:
        db_table = "job_discovery_sources"
        indexes = [models.Index(fields=["job", "run_id"])]

    job = models.ForeignKey(
        DiscoveredJob,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    run_id = models.CharField(max_length=60, db_index=True)
    provider = models.CharField(max_length=40)
    source = models.ForeignKey(
        "JobSource",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="provenance",
        help_text="Registry row that produced this sighting (null for "
        "legacy company-path runs without a registry row).",
    )
    query = models.TextField(null=True, blank=True)
    search_url = models.TextField(null=True, blank=True)
    discovered_at = models.DateTimeField(auto_now_add=True)


class ATSCompany(models.Model):
    """Which ATS a company uses. Consumed by the ATS discovery worker.

    ``ats_provider`` is a registry name (``greenhouse`` / ``lever`` /
    ``ashby``); ``ats_identifier`` is the provider's board identifier
    (board token / site name / board name). Companies can also be
    supplied from the verified-boards dataset without a DB row — this
    model is the durable, admin-editable source of truth.
    """

    class Meta:
        db_table = "ats_companies"
        indexes = [
            models.Index(fields=["ats_provider", "enabled"]),
            models.Index(fields=["last_discovered_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["ats_provider", "ats_identifier"],
                name="uq_atscompany_provider_identifier",
            ),
        ]

    name = models.CharField(max_length=255)
    ats_provider = models.CharField(max_length=40, db_index=True)
    ats_identifier = models.CharField(max_length=160, db_index=True)
    careers_url = models.TextField(null=True, blank=True)
    enabled = models.BooleanField(default=True, db_index=True)
    last_discovered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.name} [{self.ats_provider}:{self.ats_identifier}]"


class JobSource(models.Model):
    """Centralized source registry: metadata/configuration, never scraping.

    One row = one discoverable source. Company ATS boards
    (``source_type="ats_company"``, ``provider="greenhouse"``,
    ``identifier=<board token>``) and future global feeds
    (``source_type="job_board"``, ``provider="arbeitnow"``,
    ``identifier=""``) share this table so the discovery engine can treat
    them polymorphically. Python implementations live in the provider
    registry (``apps.discovery.ats.base.get_ats_registry``); this model
    only says *what* exists and *how* it may be queried.

    Rate policy: per-source ``requests_per_minute`` / ``concurrency_limit``
    / ``timeout_seconds`` are optional overrides; when NULL the engine
    falls back to the provider policy in ``config/automation.yaml``
    (single source of truth, no duplication).
    """

    class SourceType(models.TextChoices):
        ATS_COMPANY = "ats_company", "ATS company"
        JOB_BOARD = "job_board", "Job board"
        COMPANY_SITE = "company_site", "Company site"
        GOVERNMENT = "government", "Government"
        RSS = "rss", "RSS"
        API = "api", "API"
        OTHER = "other", "Other"

    class DiscoveryMethod(models.TextChoices):
        PUBLIC_API = "public_api", "Public API"
        PUBLIC_JSON = "public_json", "Public JSON"
        RSS = "rss", "RSS"
        HTTP = "http", "HTTP"
        BROWSER = "browser", "Browser"

    class HealthStatus(models.TextChoices):
        HEALTHY = "healthy", "Healthy"
        DEGRADED = "degraded", "Degraded"
        FAILING = "failing", "Failing"
        DISABLED = "disabled", "Disabled"

    class Meta:
        db_table = "job_sources"
        indexes = [
            models.Index(fields=["enabled", "health_status"]),
            models.Index(fields=["provider", "source_type"]),
            models.Index(fields=["priority"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "identifier"],
                name="uq_jobsource_provider_identifier",
            ),
        ]

    name = models.CharField(max_length=255)
    source_type = models.CharField(
        max_length=20,
        choices=SourceType.choices,
        default=SourceType.ATS_COMPANY,
        db_index=True,
    )
    provider = models.CharField(
        max_length=40,
        db_index=True,
        help_text="Provider-registry key (greenhouse/lever/ashby/...).",
    )
    identifier = models.CharField(
        max_length=160,
        default="",
        blank=True,
        db_index=True,
        help_text="Board token / site / board name. Blank for global feeds.",
    )
    careers_url = models.TextField(null=True, blank=True)
    region = models.CharField(max_length=80, null=True, blank=True)
    countries = models.JSONField(
        default=list,
        blank=True,
        help_text="ISO-ish country names covered; empty = global/unknown.",
    )
    language = models.CharField(max_length=10, default="en")
    discovery_method = models.CharField(
        max_length=20,
        choices=DiscoveryMethod.choices,
        default=DiscoveryMethod.PUBLIC_JSON,
    )
    requires_api_key = models.BooleanField(default=False)
    requires_login = models.BooleanField(default=False)
    application_url_available = models.BooleanField(default=True)
    enabled = models.BooleanField(default=True, db_index=True)
    priority = models.IntegerField(
        default=100,
        help_text="Lower runs first in the discovery engine.",
    )
    concurrency_limit = models.IntegerField(null=True, blank=True)
    requests_per_minute = models.IntegerField(null=True, blank=True)
    timeout_seconds = models.IntegerField(default=20)
    capabilities = models.JSONField(
        default=list,
        blank=True,
        help_text="Source-level capability overrides; empty = provider default.",
    )
    last_success_at = models.DateTimeField(null=True, blank=True)
    last_failure_at = models.DateTimeField(null=True, blank=True)
    consecutive_failures = models.PositiveIntegerField(default=0)
    health_status = models.CharField(
        max_length=20,
        choices=HealthStatus.choices,
        default=HealthStatus.HEALTHY,
        db_index=True,
    )
    source_metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.name} [{self.provider}:{self.identifier or '-'}]"
