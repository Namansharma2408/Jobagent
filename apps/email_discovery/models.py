"""Email Discovery & Enrichment Models.

Relational schema for the self-hosted email discovery system.

Models:
- EmailCandidate: One discovered email for a contact
- CompanyEmailPattern: Learned email pattern for a domain
- EmailVerificationResult: Verification outcome for a candidate
- EmailDiscoveryRun: Batch run tracking
- DiscoverySourceEvidence: Provenance for each discovery
"""

from __future__ import annotations

import uuid

from django.db import models

from apps.leadgen.models import Contact, Company


# --------------------------------------------------------------------------
# Verification Status Choices
# --------------------------------------------------------------------------

VERIFICATION_PUBLICLY_CONFIRMED = "publicly_confirmed"
VERIFICATION_DATABASE_MATCH = "database_match"
VERIFICATION_PATTERN_INFERRED = "pattern_inferred"
VERIFICATION_SYNTAX_VALID = "syntax_valid"
VERIFICATION_MX_VALID = "mx_valid"
VERIFICATION_SMTP_SUPPORTED = "smtp_supported"
VERIFICATION_CATCH_ALL = "catch_all"
VERIFICATION_UNKNOWN = "unknown"
VERIFICATION_INVALID = "invalid"
VERIFICATION_UNVERIFIABLE = "unverifiable"

VERIFICATION_STATUS_CHOICES = [
    (VERIFICATION_PUBLICLY_CONFIRMED, "Publicly confirmed (found on company site, public doc, etc.)"),
    (VERIFICATION_DATABASE_MATCH, "Matched existing database record"),
    (VERIFICATION_PATTERN_INFERRED, "Inferred from learned company pattern"),
    (VERIFICATION_SYNTAX_VALID, "Syntax valid only"),
    (VERIFICATION_MX_VALID, "MX records exist"),
    (VERIFICATION_SMTP_SUPPORTED, "SMTP conversation succeeded"),
    (VERIFICATION_CATCH_ALL, "Catch-all domain (accepts all)"),
    (VERIFICATION_UNKNOWN, "Unable to verify"),
    (VERIFICATION_INVALID, "Invalid (no MX, disposable, malformed)"),
    (VERIFICATION_UNVERIFIABLE, "Cannot be verified (port 25 blocked, etc.)"),
]

# Discovery Method Choices
DISCOVERY_DATABASE_LOOKUP = "database_lookup"
DISCOVERY_PUBLIC_WEBSITE = "public_website"
DISCOVERY_PATTERN_INFERENCE = "pattern_inference"
DISCOVERY_COMPANY_RESOLVER = "company_resolver"
DISCOVERY_MCP_SMTP = "mcp_smtp"
DISCOVERY_MCP_HARVEST = "mcp_harvest"

DISCOVERY_METHOD_CHOICES = [
    (DISCOVERY_DATABASE_LOOKUP, "Existing database lookup"),
    (DISCOVERY_PUBLIC_WEBSITE, "Public website extraction"),
    (DISCOVERY_PATTERN_INFERENCE, "Pattern inference from learned conventions"),
    (DISCOVERY_COMPANY_RESOLVER, "Company domain resolution"),
    (DISCOVERY_MCP_SMTP, "MCP server SMTP verification"),
    (DISCOVERY_MCP_HARVEST, "MCP server deep harvest"),
]


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class EmailCandidate(models.Model):
    """A discovered email candidate for a contact."""

    class Meta:
        db_table = "email_discovery_candidates"
        indexes = [
            models.Index(fields=["contact"]),
            models.Index(fields=["normalized_email"]),
            models.Index(fields=["verification_status"]),
            models.Index(fields=["discovery_method"]),
            models.Index(fields=["first_discovered_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["contact", "normalized_email"],
                name="uq_email_candidate_contact_email",
            ),
        ]

    candidate_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name="email_candidates",
    )
    email = models.EmailField(max_length=255)
    normalized_email = models.EmailField(max_length=255, db_index=True)
    discovery_method = models.CharField(
        max_length=40, choices=DISCOVERY_METHOD_CHOICES, db_index=True
    )
    discovery_confidence = models.FloatField(default=0.0)  # 0.0-1.0
    identity_confidence = models.FloatField(default=0.0)   # 0.0-1.0
    verification_confidence = models.FloatField(default=0.0)  # 0.0-1.0
    verification_status = models.CharField(
        max_length=40,
        choices=VERIFICATION_STATUS_CHOICES,
        default=VERIFICATION_UNKNOWN,
        db_index=True,
    )
    source_url = models.URLField(max_length=500, null=True, blank=True)
    evidence_json = models.JSONField(default=dict)
    first_discovered_at = models.DateTimeField(auto_now_add=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.email} ({self.verification_status}) for {self.contact.full_name}"


class CompanyEmailPattern(models.Model):
    """Learned email pattern for a company domain."""

    class Meta:
        db_table = "email_discovery_company_patterns"
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["domain"]),
            models.Index(fields=["pattern"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "domain", "pattern"],
                name="uq_company_email_pattern",
            ),
        ]

    pattern_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="email_patterns",
    )
    domain = models.CharField(max_length=255, db_index=True)
    pattern = models.CharField(max_length=60)  # e.g., "{first}.{last}"
    supporting_examples = models.JSONField(default=list)  # List of {email, name, source}
    confidence = models.FloatField(default=0.0)  # 0.0-1.0
    discovered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.pattern} @ {self.domain} (confidence={self.confidence:.2f})"


class EmailVerificationResult(models.Model):
    """Verification outcome for an email candidate."""

    class Meta:
        db_table = "email_discovery_verification_results"
        indexes = [
            models.Index(fields=["candidate"]),
            models.Index(fields=["verified_at"]),
        ]

    result_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    candidate = models.OneToOneField(
        EmailCandidate,
        on_delete=models.CASCADE,
        related_name="verification_result",
    )
    # Stage 1: Syntax
    syntax_valid = models.BooleanField(default=False)
    # Stage 2: DNS/MX
    mx_exists = models.BooleanField(default=False)
    mx_hosts = models.JSONField(default=list)
    dns_health = models.JSONField(default=dict)  # resolvers_ok, agreement, spf, dmarc, provider
    # Stage 3: Gravatar
    gravatar_exists = models.BooleanField(default=False)
    # Stage 4: SMTP (optional)
    smtp_verified = models.BooleanField(default=False)
    catch_all = models.BooleanField(default=False)
    port25_blocked = models.BooleanField(default=False)
    # Classification
    disposable = models.BooleanField(default=False)
    free_provider = models.BooleanField(default=False)
    role_account = models.BooleanField(default=False)
    # Metadata
    verified_at = models.DateTimeField(auto_now_add=True)
    verification_method = models.CharField(max_length=40, default="local")

    def __str__(self) -> str:
        return f"Verification for {self.candidate.email}: {self.verification_method}"


class EmailDiscoveryRun(models.Model):
    """Tracking for a batch email discovery run."""

    class Meta:
        db_table = "email_discovery_runs"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["started_at"]),
        ]

    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"
    STATUS_PARTIAL = "partial"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
        (STATUS_PARTIAL, "Partially Completed"),
    ]

    run_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    contacts_processed = models.IntegerField(default=0)
    emails_discovered = models.IntegerField(default=0)
    emails_verified = models.IntegerField(default=0)
    emails_safe = models.IntegerField(default=0)
    emails_risky = models.IntegerField(default=0)
    emails_bad = models.IntegerField(default=0)
    errors = models.JSONField(default=list)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    checkpoint = models.JSONField(default=dict)  # Resume state
    config_snapshot = models.JSONField(default=dict)  # Config used for this run

    def __str__(self) -> str:
        return f"Run {self.run_id}: {self.status} ({self.emails_discovered} discovered)"


class DiscoverySourceEvidence(models.Model):
    """Provenance for each discovery source."""

    class Meta:
        db_table = "email_discovery_source_evidence"
        indexes = [
            models.Index(fields=["candidate"]),
            models.Index(fields=["source_type"]),
        ]

    evidence_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    candidate = models.ForeignKey(
        EmailCandidate,
        on_delete=models.CASCADE,
        related_name="source_evidence",
    )
    source_type = models.CharField(max_length=40, db_index=True)
    source_url = models.URLField(max_length=500, null=True, blank=True)
    evidence = models.JSONField(default=dict)
    discovered_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.source_type} evidence for {self.candidate.email}"