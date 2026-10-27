"""Relational schema for the hiring-manager discovery system.

Three record families:

``Company``
    One row per employer. Carries the size evidence (exact count or
    reported band), the industry, the parent/subsidiary relation and the
    verification state of the company itself.

``Contact``
    One row per discovered person. Carries the persona classification,
    the hiring evidence, the lead score, the outreach workflow state and
    the opt-out flags.

Supporting tables:

``ContactSourceRecord``
    Provenance: every sighting of a contact by a source, with the
    permission/licensing basis of the dataset that produced it.

``SearchQueryRecord``
    The query registry: one row per (source, persona, geography, ...) plan
    entry, with its execution status and counters.

``DiscoveryLedgerEntry``
    One row per query execution, with the counts required for auditing
    and the checkpoint used to resume an interrupted run.

``ReviewItem``
    The manual review queue (contacts and companies whose evidence is
    incomplete or contradictory).
"""

from __future__ import annotations

import uuid

from django.db import models
from django.db.models import Q


# --------------------------------------------------------------------------
# Vocabularies
# --------------------------------------------------------------------------

PERSONA_TIER_A = "tier_a_direct_technical_hiring"
PERSONA_TIER_B = "tier_b_technical_recruitment"
PERSONA_TIER_C = "tier_c_leadership"
PERSONA_UNCLASSIFIED = "unclassified"

PERSONA_CHOICES = [
    (PERSONA_TIER_A, "Tier A - direct technical hiring decision-maker"),
    (PERSONA_TIER_B, "Tier B - technical recruitment professional"),
    (PERSONA_TIER_C, "Tier C - founder / company leadership"),
    (PERSONA_UNCLASSIFIED, "Unclassified (review required)"),
]

VERIFICATION_VERIFIED = "verified"
VERIFICATION_PARTIAL = "partially_verified"
VERIFICATION_REVIEW = "needs_review"
VERIFICATION_UNVERIFIED = "unverified"
VERIFICATION_REJECTED = "rejected"

VERIFICATION_CHOICES = [
    (VERIFICATION_VERIFIED, "Verified against an authorized source"),
    (VERIFICATION_PARTIAL, "Relevant but incompletely verified"),
    (VERIFICATION_REVIEW, "Needs manual review"),
    (VERIFICATION_UNVERIFIED, "Unverified candidate"),
    (VERIFICATION_REJECTED, "Rejected (ineligible or contradicted)"),
]

SIZE_BAND_50_200 = "50-200"
SIZE_BAND_201_500 = "201-500"
SIZE_BAND_501_1000 = "501-1000"
SIZE_BAND_1001_5000 = "1001-5000"

SIZE_BAND_CHOICES = [
    (SIZE_BAND_50_200, "50-200 employees"),
    (SIZE_BAND_201_500, "201-500 employees"),
    (SIZE_BAND_501_1000, "501-1000 employees"),
    (SIZE_BAND_1001_5000, "1001-5000 employees"),
]

#: Opt-out states are enforced on import, on export and on outreach.
OUTREACH_NOT_REVIEWED = "not_reviewed"
OUTREACH_READY = "ready_for_outreach"
OUTREACH_DRAFTED = "message_drafted"
OUTREACH_CONTACTED = "manually_contacted"
OUTREACH_REPLIED = "replied"
OUTREACH_FOLLOW_UP = "follow_up_due"
OUTREACH_NOT_RELEVANT = "not_relevant"
OUTREACH_OPTED_OUT = "opted_out"

OUTREACH_CHOICES = [
    (OUTREACH_NOT_REVIEWED, "Not reviewed"),
    (OUTREACH_READY, "Ready for personalized outreach"),
    (OUTREACH_DRAFTED, "Message drafted"),
    (OUTREACH_CONTACTED, "Manually contacted"),
    (OUTREACH_REPLIED, "Replied"),
    (OUTREACH_FOLLOW_UP, "Follow-up due"),
    (OUTREACH_NOT_RELEVANT, "Not relevant"),
    (OUTREACH_OPTED_OUT, "Opted out / do not contact"),
]


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class Company(models.Model):
    """An employer that a contact is associated with."""

    class Meta:
        db_table = "leadgen_companies"
        indexes = [
            models.Index(fields=["normalized_name"]),
            models.Index(fields=["domain"]),
            models.Index(fields=["employee_count_exact"]),
            models.Index(fields=["verification_status"]),
        ]

    company_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    #: Stable dedup key: normalized name + domain (see companies.resolve_company).
    key = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255)
    normalized_name = models.CharField(max_length=255, db_index=True)
    website = models.CharField(max_length=500, null=True, blank=True)
    domain = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    linkedin_url = models.CharField(max_length=500, null=True, blank=True)
    industry = models.CharField(max_length=160, null=True, blank=True, db_index=True)

    employee_count_min = models.IntegerField(null=True, blank=True)
    employee_count_max = models.IntegerField(null=True, blank=True)
    employee_count_exact = models.IntegerField(null=True, blank=True)
    size_band = models.CharField(max_length=20, null=True, blank=True)
    size_confidence = models.CharField(max_length=20, default="unknown")
    size_source = models.CharField(max_length=160, null=True, blank=True)
    size_observed_at = models.DateTimeField(null=True, blank=True)

    country = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    region = models.CharField(max_length=60, null=True, blank=True, db_index=True)

    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="subsidiaries",
    )
    aliases = models.JSONField(default=list)

    source_name = models.CharField(max_length=120, null=True, blank=True)
    source_record_id = models.CharField(max_length=160, null=True, blank=True)
    verification_status = models.CharField(
        max_length=30, default=VERIFICATION_UNVERIFIED, choices=VERIFICATION_CHOICES
    )
    notes = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.name} ({self.size_band or 'size unknown'})"


class ContactQuerySet(models.QuerySet):
    """Query helpers for the contact table.

    ``eligible()`` is the SQL translation of :attr:`Contact.is_eligible`.
    Both must agree: the property is used for single rows, the queryset
    for bulk work (exports, the target counter, the report).
    """

    def eligible(self, *, min_employees: int = 50, max_employees: int = 5000):
        """Contacts that pass every hard eligibility gate.

        A contact is eligible when it has a persona, is not suppressed,
        was not rejected, and its employer's size is inside the target
        range.  A high lead score never overrides a failed gate.
        """
        from django.db.models.functions import Coalesce

        # ``size_eligibility`` semantics, translated to SQL: an exact
        # count wins; otherwise the reported range must overlap the
        # target range; a missing size is never eligible.
        effective = self.annotate(
            effective_min=Coalesce(
                "employee_count_min", "employee_count_max", output_field=models.IntegerField()
            ),
            effective_max=Coalesce(
                "employee_count_max", "employee_count_min", output_field=models.IntegerField()
            ),
        )
        size_ok = (
            Q(employee_count_exact__isnull=False)
            & Q(employee_count_exact__gte=min_employees)
            & Q(employee_count_exact__lte=max_employees)
        ) | (
            Q(employee_count_exact__isnull=True)
            & Q(effective_min__isnull=False)
            & Q(effective_max__gte=min_employees)
            & Q(effective_min__lte=max_employees)
        )
        return (
            effective.filter(
                opt_out=False,
                do_not_contact=False,
                name_obfuscated=False,
                persona_category__in=[
                    PERSONA_TIER_A,
                    PERSONA_TIER_B,
                    PERSONA_TIER_C,
                ],
            )
            .exclude(verification_status=VERIFICATION_REJECTED)
            # A role that is not current (a historical title) is not an
            # active hiring decision-maker.  Records that carry no
            # employment evidence at all are kept.
            .filter(
                Q(technical_hiring_evidence__employment_current=True)
                | Q(technical_hiring_evidence__employment_current__isnull=True)
            )
            .filter(size_ok)
        )


class Contact(models.Model):
    """A discovered hiring decision-maker or technical recruiter."""

    class Meta:
        db_table = "leadgen_contacts"
        indexes = [
            models.Index(fields=["persona_category"]),
            models.Index(fields=["verification_status"]),
            models.Index(fields=["lead_score"]),
            models.Index(fields=["contact_country"]),
            models.Index(fields=["company"]),
            models.Index(fields=["duplicate_group_id"]),
            models.Index(fields=["outreach_status"]),
        ]

    objects = ContactQuerySet.as_manager()

    contact_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)

    first_name = models.CharField(max_length=120, null=True, blank=True)
    last_name = models.CharField(max_length=120, null=True, blank=True)
    full_name = models.CharField(max_length=255, db_index=True)
    normalized_name = models.CharField(max_length=255, db_index=True)
    #: True when the source returned a masked last name (e.g. "Do***e").
    #: The identity is not confirmed, so the record is never eligible
    #: until an enrichment pass returns the real name.
    name_obfuscated = models.BooleanField(default=False)

    current_job_title = models.CharField(max_length=255, null=True, blank=True)
    normalized_job_title = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    persona_category = models.CharField(
        max_length=60, default=PERSONA_UNCLASSIFIED, choices=PERSONA_CHOICES, db_index=True
    )
    #: The discovery role category (Priority A/B/C of the decision-maker
    #: taxonomy).  It is deliberately *separate* from ``persona_category``:
    #: the persona describes the influence on technical hiring, the role
    #: category describes the hiring decision-maker role itself.
    role_category = models.CharField(
        max_length=40, default="", db_index=True
    )
    #: The explainable discovery score of the profile.
    role_score = models.FloatField(default=0.0)
    #: The evidence behind the role category and the score: matched
    #: keywords, rejection reasons, the search query and the source.
    role_evidence = models.JSONField(default=dict)
    seniority = models.CharField(max_length=40, null=True, blank=True)

    linkedin_profile_url = models.CharField(max_length=500, null=True, blank=True, db_index=True)
    linkedin_public_identifier = models.CharField(max_length=160, null=True, blank=True)
    profile_url_status = models.CharField(max_length=30, default="missing")

    company = models.ForeignKey(
        Company,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="contacts",
    )
    current_company_name = models.CharField(max_length=255, null=True, blank=True)
    company_website = models.CharField(max_length=500, null=True, blank=True)
    company_linkedin_url = models.CharField(max_length=500, null=True, blank=True)
    employee_count_min = models.IntegerField(null=True, blank=True)
    employee_count_max = models.IntegerField(null=True, blank=True)
    employee_count_exact = models.IntegerField(null=True, blank=True)
    company_size_confidence = models.CharField(max_length=20, default="unknown")
    #: The permitted public source that stated the employee count (and
    #: when it was observed).  An empty value means "no evidence" - the
    #: company size stays unknown and the record needs review.
    company_size_source = models.CharField(max_length=500, null=True, blank=True)
    company_size_observed_at = models.DateTimeField(null=True, blank=True)
    industry = models.CharField(max_length=160, null=True, blank=True, db_index=True)

    contact_country = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    contact_region = models.CharField(max_length=60, null=True, blank=True, db_index=True)
    contact_city = models.CharField(max_length=160, null=True, blank=True)
    remote_hiring_relevance = models.CharField(max_length=30, default="unknown")

    technical_hiring_evidence = models.JSONField(default=dict)
    active_job_postings_url = models.CharField(max_length=500, null=True, blank=True)
    relevant_job_families = models.JSONField(default=list)
    public_professional_contact_channel = models.CharField(max_length=255, null=True, blank=True)

    source_name = models.CharField(max_length=120, null=True, blank=True, db_index=True)
    source_record_id = models.CharField(max_length=160, null=True, blank=True)
    source_url = models.CharField(max_length=500, null=True, blank=True)

    first_discovered_at = models.DateTimeField(auto_now_add=True)
    last_verified_at = models.DateTimeField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=30, default=VERIFICATION_UNVERIFIED, choices=VERIFICATION_CHOICES, db_index=True
    )
    confidence_score = models.FloatField(default=0.0)
    confidence_level = models.CharField(max_length=20, default="low")
    lead_score = models.FloatField(default=0.0, db_index=True)
    lead_score_breakdown = models.JSONField(default=dict)

    duplicate_group_id = models.CharField(max_length=64, null=True, blank=True, db_index=True)
    is_duplicate_group_primary = models.BooleanField(default=True)
    merged_into = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="duplicates",
    )

    outreach_status = models.CharField(
        max_length=40, default=OUTREACH_NOT_REVIEWED, choices=OUTREACH_CHOICES, db_index=True
    )
    last_contacted_at = models.DateTimeField(null=True, blank=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)

    opt_out = models.BooleanField(default=False, db_index=True)
    do_not_contact = models.BooleanField(default=False, db_index=True)

    notes = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.full_name} @ {self.current_company_name or '?'}"

    @property
    def is_eligible(self) -> bool:
        """Hard eligibility: persona + verified size + not suppressed.

        A high lead score never overrides a failed eligibility check.
        A masked name is never eligible: the identity is unconfirmed.
        """
        from apps.leadgen.companies import size_eligibility

        if self.opt_out or self.do_not_contact:
            return False
        if self.name_obfuscated:
            return False
        if self.persona_category not in (
            PERSONA_TIER_A,
            PERSONA_TIER_B,
            PERSONA_TIER_C,
        ):
            return False
        if self.verification_status == VERIFICATION_REJECTED:
            return False
        if (self.technical_hiring_evidence or {}).get("employment_current") is False:
            # A historical role is not an active hiring decision-maker.
            return False
        return size_eligibility(
            exact=self.employee_count_exact,
            minimum=self.employee_count_min,
            maximum=self.employee_count_max,
        ) == "eligible"


class ContactSourceRecord(models.Model):
    """Provenance for one sighting of a contact by one source."""

    class Meta:
        db_table = "leadgen_contact_sources"
        indexes = [
            models.Index(fields=["contact"]),
            models.Index(fields=["source_name"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["source_name", "source_record_id"],
                name="uq_leadgen_source_record",
            ),
        ]

    contact = models.ForeignKey(
        Contact, on_delete=models.CASCADE, related_name="provenance"
    )
    source_name = models.CharField(max_length=120, db_index=True)
    source_record_id = models.CharField(max_length=160)
    source_url = models.CharField(max_length=500, null=True, blank=True)
    #: The permission/licensing basis of the dataset (e.g. "user_export").
    permission_basis = models.CharField(max_length=120, default="unspecified")
    observed_at = models.DateTimeField(null=True, blank=True)
    payload_hash = models.CharField(max_length=64, null=True, blank=True)
    raw_payload = models.JSONField(default=dict)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.source_name}:{self.source_record_id}"


class SearchQueryRecord(models.Model):
    """Registry entry for one planned search query."""

    class Meta:
        db_table = "leadgen_search_queries"
        indexes = [
            models.Index(fields=["source_name"]),
            models.Index(fields=["persona"]),
            models.Index(fields=["status"]),
        ]

    query_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    source_name = models.CharField(max_length=120, db_index=True)
    persona = models.CharField(max_length=60, db_index=True)
    country = models.CharField(max_length=80, null=True, blank=True)
    region = models.CharField(max_length=60, null=True, blank=True)
    industry = models.CharField(max_length=160, null=True, blank=True)
    size_band = models.CharField(max_length=20, null=True, blank=True)
    seniority = models.CharField(max_length=40, null=True, blank=True)
    query_text = models.TextField()
    query_dialect = models.CharField(max_length=40, default="plain")
    filters = models.JSONField(default=dict)
    #: The discovery role category the query searches for (Priority A/B/C).
    role_category = models.CharField(max_length=40, default="", db_index=True)
    #: The category of the last failure of this query (empty when the
    #: query completed).
    error_category = models.CharField(max_length=40, default="")
    status = models.CharField(max_length=30, default="planned", db_index=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    run_count = models.PositiveIntegerField(default=0)
    records_returned = models.PositiveIntegerField(default=0)
    new_records = models.PositiveIntegerField(default=0)
    duplicate_records = models.PositiveIntegerField(default=0)
    ineligible_records = models.PositiveIntegerField(default=0)
    review_records = models.PositiveIntegerField(default=0)
    #: Resume state of an interrupted execution (page number, cursor).
    checkpoint = models.JSONField(default=dict)
    #: Provider credits spent on this query (zero for a source that has
    #: no metered provider - the column is kept so the ledger stays
    #: comparable across sources).
    credits_used = models.PositiveIntegerField(default=0)
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.source_name}:{self.persona}:{self.country or '*'}"


class DiscoveryLedgerEntry(models.Model):
    """One execution of a query: counts, errors, checkpoint."""

    class Meta:
        db_table = "leadgen_discovery_ledger"
        indexes = [
            models.Index(fields=["query"]),
            models.Index(fields=["executed_at"]),
        ]

    ledger_id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    query = models.ForeignKey(
        SearchQueryRecord, null=True, blank=True, on_delete=models.SET_NULL, related_name="ledger"
    )
    source_name = models.CharField(max_length=120, db_index=True)
    executed_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=30, default="completed")
    records_returned = models.PositiveIntegerField(default=0)
    new_records = models.PositiveIntegerField(default=0)
    duplicate_records = models.PositiveIntegerField(default=0)
    ineligible_records = models.PositiveIntegerField(default=0)
    review_records = models.PositiveIntegerField(default=0)
    errors = models.JSONField(default=list)
    rate_limited = models.BooleanField(default=False)
    #: Resume state (page token / offset) of an interrupted execution.
    checkpoint = models.JSONField(default=dict)
    duration_ms = models.PositiveIntegerField(default=0)
    #: How many HTTP requests the execution made.
    requests_made = models.PositiveIntegerField(default=0)
    #: How many provider pages the execution fetched.
    pages_fetched = models.PositiveIntegerField(default=0)
    #: Provider credits spent (zero when the source has no metered
    #: provider).
    credits_used = models.PositiveIntegerField(default=0)
    #: The discovery metrics of **this** execution: requests, pages,
    #: raw URLs, valid profile URLs, unique profiles, named profiles,
    #: relevant roles, resolved employers and verified company sizes.
    #: The counters are additive and never replace the columns above,
    #: so the ledger stays comparable with the sources that do not
    #: publish them.
    metrics = models.JSONField(default=dict)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.source_name}@{self.executed_at:%Y-%m-%d %H:%M:%S}"


class ReviewItem(models.Model):
    """A record that needs a human decision before it is usable."""

    class Meta:
        db_table = "leadgen_review_items"
        indexes = [
            models.Index(fields=["subject_type"]),
            models.Index(fields=["status"]),
        ]

    subject_type = models.CharField(max_length=20, default="contact")
    subject_id = models.CharField(max_length=64, db_index=True)
    reason = models.CharField(max_length=120)
    detail = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, default="open", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.CharField(max_length=120, null=True, blank=True)

    def __str__(self) -> str:  # pragma: no cover - admin/debug helper
        return f"{self.subject_type}:{self.subject_id}:{self.reason}"
