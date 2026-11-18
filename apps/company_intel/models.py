"""Company intelligence models (Phase 1 subset).

Design notes:

* The canonical company entity stays ``apps.leadgen.Company`` — no parallel
  company table. Ecosystem identity (Waas id/slug/batch) lives in
  :class:`CompanySourceRecord` as provenance.
* :class:`CompanySource` is the company-source registry, the analog of
  ``apps.discovery.models.JobSource`` for company ecosystems.
"""

from __future__ import annotations

from django.db import models


class CompanySource(models.Model):
    """Registry row for one company ecosystem source (e.g. Waas directory)."""

    class HealthStatus(models.TextChoices):
        HEALTHY = "healthy", "Healthy"
        DEGRADED = "degraded", "Degraded"
        FAILING = "failing", "Failing"
        DISABLED = "disabled", "Disabled"

    class DiscoveryMethod(models.TextChoices):
        BROWSER = "browser", "Browser (authenticated session)"
        HTTP = "http", "HTTP"
        API = "api", "API"
        FILE = "file", "Saved HTML capture"

    class Meta:
        db_table = "company_sources"
        indexes = [
            models.Index(fields=["enabled", "health_status"]),
            models.Index(fields=["provider", "source_type"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "name"], name="uq_companysource_provider_name"
            ),
        ]

    provider = models.CharField(max_length=40, db_index=True)
    name = models.CharField(max_length=120, db_index=True)
    title = models.CharField(max_length=255, default="")
    source_type = models.CharField(max_length=40, default="company_directory")
    base_url = models.CharField(max_length=500, null=True, blank=True)
    requires_login = models.BooleanField(default=True)
    discovery_method = models.CharField(
        max_length=20, choices=DiscoveryMethod.choices, default=DiscoveryMethod.BROWSER
    )
    enabled = models.BooleanField(default=True, db_index=True)
    priority = models.IntegerField(default=100)
    timeout_seconds = models.IntegerField(default=30)
    #: Resume state of the latest run: pages/cursor done. Opaque to callers.
    checkpoint = models.JSONField(default=dict, blank=True)
    consecutive_failures = models.PositiveIntegerField(default=0)
    health_status = models.CharField(
        max_length=20,
        choices=HealthStatus.choices,
        default=HealthStatus.HEALTHY,
        db_index=True,
    )
    last_success_at = models.DateTimeField(null=True, blank=True)
    last_failure_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.provider}:{self.name}"


class CompanySourceRecord(models.Model):
    """Provenance: one sighting of a company on one source.

    ``source_record_id`` is the source-native stable id. For Waas this is
    the slug (stable, unique, present on directory cards and detail
    pages); the numeric Waas id is kept in ``raw_payload``.
    """

    class Meta:
        db_table = "company_source_records"
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["source", "yc_batch"]),
            models.Index(fields=["observed_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "source_record_id"],
                name="uq_companyrecord_source_record",
            ),
        ]

    source = models.ForeignKey(
        CompanySource, on_delete=models.CASCADE, related_name="records"
    )
    company = models.ForeignKey(
        "leadgen.Company", on_delete=models.CASCADE, related_name="source_records"
    )
    source_record_id = models.CharField(max_length=160, db_index=True)
    profile_url = models.TextField()
    yc_slug = models.CharField(max_length=160, null=True, blank=True, db_index=True)
    yc_batch = models.CharField(max_length=10, null=True, blank=True, db_index=True)
    website_display = models.CharField(max_length=255, null=True, blank=True)
    #: Waas is_hiring badge. A signal only — never proof of an open verified job.
    is_hiring = models.BooleanField(null=True, blank=True)
    visible_jobs = models.PositiveIntegerField(default=0)
    observed_at = models.DateTimeField(auto_now=True)
    payload_hash = models.CharField(max_length=64, null=True, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.source.provider}:{self.source_record_id}"


class CompanySignal(models.Model):
    """Time-bound hiring/quality signal observed on a source.

    ``kind`` vocabulary: ``waas_is_hiring`` · ``visible_jobs`` ·
    ``careers_page_seen`` · ``ats_detected`` · ``job_posted`` · ``job_closed``.
    """

    class Meta:
        db_table = "company_signals"
        indexes = [
            models.Index(fields=["company", "kind"]),
            models.Index(fields=["observed_at"]),
        ]

    company = models.ForeignKey(
        "leadgen.Company", on_delete=models.CASCADE, related_name="signals"
    )
    source = models.ForeignKey(
        CompanySource,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="signals",
    )
    kind = models.CharField(max_length=60, db_index=True)
    value = models.JSONField(default=dict, blank=True)
    confidence = models.CharField(max_length=20, default="reported")
    observed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.company_id}:{self.kind}"


class CompanyEnrichment(models.Model):
    """Outcome of crawling a company's public web presence."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        PARTIAL = "partial", "Partial"
        FAILED = "failed", "Failed"

    class Meta:
        db_table = "company_enrichments"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["ats_provider"]),
        ]

    company = models.OneToOneField(
        "leadgen.Company", on_delete=models.CASCADE, related_name="enrichment"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    website = models.CharField(max_length=500, null=True, blank=True)
    website_verified = models.BooleanField(default=False)
    careers_url = models.TextField(null=True, blank=True)
    careers_found_via = models.CharField(max_length=40, null=True, blank=True)
    ats_provider = models.CharField(max_length=40, null=True, blank=True)
    ats_identifier = models.CharField(max_length=160, null=True, blank=True)
    ats_url = models.TextField(null=True, blank=True)
    ats_supported = models.BooleanField(default=False)
    pages = models.JSONField(default=dict, blank=True)
    social_urls = models.JSONField(default=dict, blank=True)
    error = models.TextField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Enrichment<{self.company_id}:{self.status}>"


class CompanyJobOpportunity(models.Model):
    """Canonical opportunity: the same job seen on many sources is one row.

    Identity: ``fingerprint = sha256(company_id | normalized_title | normalized_location)``.
    """

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CLOSED = "closed", "Closed"
        UNKNOWN = "unknown", "Unknown"

    class Meta:
        db_table = "company_job_opportunities"
        indexes = [
            models.Index(fields=["company", "status"]),
            models.Index(fields=["status", "last_seen_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["fingerprint"], name="uq_companyjobopportunity_fingerprint"
            ),
        ]

    company = models.ForeignKey(
        "leadgen.Company", on_delete=models.CASCADE, related_name="opportunities"
    )
    fingerprint = models.CharField(max_length=64, unique=True)
    title = models.CharField(max_length=255)
    normalized_title = models.CharField(max_length=255, db_index=True)
    location = models.CharField(max_length=255, null=True, blank=True)
    remote = models.BooleanField(null=True, blank=True)
    employment_type = models.CharField(max_length=60, null=True, blank=True)
    salary_min = models.FloatField(null=True, blank=True)
    salary_max = models.FloatField(null=True, blank=True)
    currency = models.CharField(max_length=10, null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    expired_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.company_id}:{self.title}"


class CompanyQualification(models.Model):
    """Current qualification verdict for one company (one row per company)."""

    class Status(models.TextChoices):
        PRIORITY_A = "priority_a", "Priority A"
        PRIORITY_B = "priority_b", "Priority B"
        REVIEW_REQUIRED = "review_required", "Review required"
        REJECTED = "rejected", "Rejected"

    class Meta:
        db_table = "company_qualifications"
        indexes = [
            models.Index(fields=["status", "score"]),
            models.Index(fields=["scored_at"]),
        ]

    company = models.OneToOneField(
        "leadgen.Company", on_delete=models.CASCADE, related_name="qualification"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, db_index=True
    )
    score = models.FloatField(default=0.0)
    breakdown = models.JSONField(default=dict, blank=True)
    rejection_reasons = models.JSONField(default=list, blank=True)
    weights_snapshot = models.JSONField(default=dict, blank=True)
    scored_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.company_id}:{self.status}({self.score:.0f})"


class CompanyScoreHistory(models.Model):
    """Append-only score log — every scoring run adds one row."""

    class Meta:
        db_table = "company_score_history"
        indexes = [models.Index(fields=["company", "created_at"])]

    company = models.ForeignKey(
        "leadgen.Company", on_delete=models.CASCADE, related_name="score_history"
    )
    score = models.FloatField()
    status = models.CharField(max_length=20)
    trigger = models.CharField(max_length=60, default="manual")
    breakdown = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.company_id}:{self.score:.1f}@{self.created_at:%Y-%m-%d}"


class CompanyEmployment(models.Model):
    """Time-bound person ↔ company association discovered on a source.

    A person may change jobs: each observation updates ``observed_at`` /
    ``confidence``; associations to other companies are closed out when a
    new current role is confirmed (``is_current=False`` + ``employment_end``).
    """

    class Meta:
        db_table = "company_employments"
        indexes = [
            models.Index(fields=["company", "is_current"]),
            models.Index(fields=["contact"]),
            models.Index(fields=["role_category"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["contact", "company", "role_category"],
                name="uq_employment_contact_company_role",
            ),
        ]

    contact = models.ForeignKey(
        "leadgen.Contact", on_delete=models.CASCADE, related_name="employments"
    )
    company = models.ForeignKey(
        "leadgen.Company", on_delete=models.CASCADE, related_name="employments"
    )
    role_category = models.CharField(max_length=40, db_index=True)
    job_title = models.CharField(max_length=255, null=True, blank=True)
    source = models.CharField(max_length=60, db_index=True)
    source_detail = models.TextField(null=True, blank=True)
    confidence = models.FloatField(default=0.5)
    employment_start = models.DateTimeField(null=True, blank=True)
    employment_end = models.DateTimeField(null=True, blank=True)
    is_current = models.BooleanField(default=True, db_index=True)
    observed_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        current = "current" if self.is_current else "former"
        return f"{self.contact_id} @ {self.company_id} ({self.role_category}, {current})"


class CompanyTargetingRun(models.Model):
    """One recoverable orchestration workflow per company.

    State is persisted on this row (``state``/``status``/``checkpoint``);
    every transition is also appended to ``CompanyTargetingEvent`` so the
    run is fully auditable and resumable after interruption.
    """

    class State(models.TextChoices):
        DISCOVERED = "discovered", "Discovered"
        ENRICHMENT_PENDING = "enrichment_pending", "Enrichment pending"
        ENRICHING = "enriching", "Enriching"
        ENRICHED = "enriched", "Enriched"
        QUALIFICATION_PENDING = "qualification_pending", "Qualification pending"
        QUALIFIED = "qualified", "Qualified"
        PEOPLE_DISCOVERY_PENDING = "people_discovery_pending", "People discovery pending"
        PEOPLE_ENRICHED = "people_enriched", "People enriched"
        OPPORTUNITIES_DISCOVERED = "opportunities_discovered", "Opportunities discovered"
        MATCHING_PENDING = "matching_pending", "Matching pending"
        TARGET_READY = "target_ready", "Target ready"
        ENGAGEMENT_IN_PROGRESS = "engagement_in_progress", "Engagement in progress"
        MONITORING = "monitoring", "Monitoring"
        REJECTED = "rejected", "Rejected"
        STALE = "stale", "Stale"
        ENRICHMENT_FAILED = "enrichment_failed", "Enrichment failed"
        SOURCE_BLOCKED = "source_blocked", "Source blocked"
        MANUAL_REVIEW = "manual_review", "Manual review"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        PARTIAL = "partial", "Partial"
        FAILED = "failed", "Failed"
        BLOCKED = "blocked", "Blocked"

    class Meta:
        db_table = "company_targeting_runs"
        indexes = [
            models.Index(fields=["state", "status"]),
            models.Index(fields=["updated_at"]),
        ]

    company = models.OneToOneField(
        "leadgen.Company", on_delete=models.CASCADE, related_name="targeting_run"
    )
    state = models.CharField(
        max_length=40, choices=State.choices, default=State.DISCOVERED, db_index=True
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    current_step = models.CharField(max_length=60, default="")
    checkpoint = models.JSONField(default=dict, blank=True)
    error = models.TextField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.company_id}:{self.state}({self.status})"


class CompanyTargetingEvent(models.Model):
    """Append-only audit log for targeting runs."""

    class Meta:
        db_table = "company_targeting_events"
        indexes = [
            models.Index(fields=["run", "created_at"]),
            models.Index(fields=["step", "created_at"]),
        ]

    run = models.ForeignKey(
        CompanyTargetingRun, on_delete=models.CASCADE, related_name="events"
    )
    from_state = models.CharField(max_length=40, blank=True, default="")
    to_state = models.CharField(max_length=40, blank=True, default="")
    step = models.CharField(max_length=60, db_index=True)
    level = models.CharField(max_length=10, default="info")
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.step}:{self.from_state}->{self.to_state}"


class OutreachCompanyAssociation(models.Model):
    """Proposed outreach between one contact and one company/opportunity.

    Draft-only: ``proposed`` associations are suggestions for the operator's
    existing outreach workflow. Never sent automatically from this table.
    """

    class Strategy(models.TextChoices):
        FOUNDER = "founder", "Founder"
        CTO = "cto", "CTO"
        ENGINEERING_MANAGER = "engineering_manager", "Engineering manager"
        RECRUITER = "recruiter", "Recruiter"
        RELEVANT_ENGINEER = "relevant_engineer", "Relevant engineer"

    class Status(models.TextChoices):
        PROPOSED = "proposed", "Proposed"
        APPROVED = "approved", "Approved"
        SENT = "sent", "Sent"
        REPLIED = "replied", "Replied"
        SUPPRESSED = "suppressed", "Suppressed"

    class Meta:
        db_table = "outreach_company_associations"
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["company"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["contact", "company", "opportunity", "strategy"],
                name="uq_outreachassoc_contact_company_opportunity_strategy",
            ),
        ]

    contact = models.ForeignKey(
        "leadgen.Contact", on_delete=models.CASCADE, related_name="company_associations"
    )
    company = models.ForeignKey(
        "leadgen.Company", on_delete=models.CASCADE, related_name="outreach_associations"
    )
    opportunity = models.ForeignKey(
        CompanyJobOpportunity,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="outreach_associations",
    )
    strategy = models.CharField(max_length=30, choices=Strategy.choices, db_index=True)
    channel = models.CharField(max_length=20, default="linkedin")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PROPOSED, db_index=True
    )
    draft = models.TextField(null=True, blank=True)
    rationale = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.strategy}:{self.company_id}->{self.contact_id}({self.status})"


class JobSourceReference(models.Model):
    """Provenance: which source(s) reported this opportunity."""

    class Meta:
        db_table = "job_source_references"
        indexes = [
            models.Index(fields=["opportunity"]),
            models.Index(fields=["provider", "external_job_id"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["opportunity", "provider", "url"],
                name="uq_jobsourceref_opportunity_url",
            ),
            models.UniqueConstraint(
                fields=["opportunity", "provider", "external_job_id"],
                name="uq_jobsourceref_opportunity_external",
            ),
        ]

    opportunity = models.ForeignKey(
        CompanyJobOpportunity, on_delete=models.CASCADE, related_name="references"
    )
    discovered_job = models.ForeignKey(
        "discovery.DiscoveredJob",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="opportunity_references",
    )
    provider = models.CharField(max_length=40, db_index=True)
    external_job_id = models.CharField(max_length=160, null=True, blank=True)
    url = models.TextField()
    seen_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.provider}:{self.external_job_id or self.url}"
