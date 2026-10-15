"""Canonical applicant-fact models.

One authoritative database (Django ``default``). Each factual concept has one
canonical row per (applicant_id, canonical_key, context). History and
conflicts are separate tables and never serve as runtime truth.
"""

from __future__ import annotations

from django.db import models


class ApplicantFact(models.Model):
    class Meta:
        db_table = "profile_applicantfact"
        constraints = [
            models.UniqueConstraint(
                fields=["applicant_id", "canonical_key", "context"],
                name="uq_applicant_fact_key_context",
            )
        ]
        indexes = [
            models.Index(fields=["canonical_key"], name="idx_fact_key"),
            models.Index(fields=["status"], name="idx_fact_status"),
            models.Index(fields=["verification_status"], name="idx_fact_verif"),
        ]

    applicant_id = models.CharField(max_length=64, default="default", db_index=True)
    canonical_key = models.CharField(max_length=255, db_index=True)
    # Portable typed storage: scalar text + structured JSON. No binary blobs here.
    value_text = models.TextField(null=True, blank=True)
    value_json = models.JSONField(null=True, blank=True)
    value_type = models.CharField(max_length=32, default="string")
    context = models.CharField(max_length=128, default="", blank=True)
    provenance = models.CharField(max_length=64, default="unknown")
    confidence = models.FloatField(default=0.0)
    verification_status = models.CharField(max_length=32, default="unverified", db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.CharField(max_length=128, null=True, blank=True)
    version = models.IntegerField(default=1)
    dependencies = models.JSONField(default=list, blank=True)
    source_reference = models.TextField(null=True, blank=True)
    valid_from = models.CharField(max_length=64, null=True, blank=True)
    valid_to = models.CharField(max_length=64, null=True, blank=True)
    status = models.CharField(max_length=32, default="active", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.applicant_id}:{self.canonical_key}[{self.context or '-'}]"

    def python_value(self):
        if self.value_json is not None and self.value_type in {
            "list", "dict", "json", "boolean", "integer", "float",
        }:
            return self.value_json
        return self.value_text


class ApplicantFactHistory(models.Model):
    """Append-only audit of canonical fact changes. Never read as truth."""

    class Meta:
        db_table = "profile_applicantfacthistory"
        indexes = [models.Index(fields=["fact", "version"], name="idx_hist_fact_ver")]

    fact = models.ForeignKey(ApplicantFact, on_delete=models.CASCADE, related_name="history")
    version = models.IntegerField()
    old_value_text = models.TextField(null=True, blank=True)
    new_value_text = models.TextField(null=True, blank=True)
    old_provenance = models.CharField(max_length=64, null=True, blank=True)
    new_provenance = models.CharField(max_length=64, null=True, blank=True)
    changed_by = models.CharField(max_length=128, default="")
    reason = models.TextField(default="")
    created_at = models.DateTimeField(auto_now_add=True)


class FactConflict(models.Model):
    """Persistent unresolved conflict requiring human review."""

    class Meta:
        db_table = "profile_factconflict"
        indexes = [models.Index(fields=["status"], name="idx_conflict_status")]

    applicant_id = models.CharField(max_length=64, default="default", db_index=True)
    canonical_key = models.CharField(max_length=255, db_index=True)
    context = models.CharField(max_length=128, default="", blank=True)
    candidate_a = models.JSONField(default=dict)
    candidate_b = models.JSONField(default=dict)
    reason = models.TextField(default="")
    status = models.CharField(max_length=32, default="pending", db_index=True)
    resolved_value_text = models.TextField(null=True, blank=True)
    resolved_by = models.CharField(max_length=128, null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ProfileQuestionStatus(models.Model):
    """DB-backed questionnaire workflow state. Answers live in ApplicantFact."""

    class Meta:
        db_table = "profile_questionstatus"
        constraints = [
            models.UniqueConstraint(
                fields=["applicant_id", "question_id"],
                name="uq_question_status",
            )
        ]
        indexes = [models.Index(fields=["status"], name="idx_qstatus")]

    PENDING = "pending"
    ANSWERED = "answered"
    SKIPPED = "skipped"
    RESOLVED_EXISTING = "resolved_by_existing_fact"
    CONFLICT = "conflict_requires_review"
    INVALIDATED = "invalidated"
    EXPIRED = "expired"

    applicant_id = models.CharField(max_length=64, default="default", db_index=True)
    question_id = models.CharField(max_length=255, db_index=True)
    fact_key = models.CharField(max_length=255, db_index=True)
    status = models.CharField(max_length=32, default="pending", db_index=True)
    attempts = models.IntegerField(default=0)
    last_error = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ProfileDocument(models.Model):
    """Canonical document metadata. File bytes stay in existing storage."""

    class Meta:
        db_table = "profile_document"

    applicant_id = models.CharField(max_length=64, default="default", db_index=True)
    doc_kind = models.CharField(max_length=32, db_index=True)  # resume | cover_letter
    path = models.CharField(max_length=512)
    filename = models.CharField(max_length=255, null=True, blank=True)
    sha256 = models.CharField(max_length=64, null=True, blank=True)
    size_bytes = models.BigIntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=128, null=True, blank=True)
    validation_status = models.CharField(max_length=32, default="unverified")
    approved_for_transmission = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
