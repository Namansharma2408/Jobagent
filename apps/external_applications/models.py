"""Persistent queue for external (non-LinkedIn) applications."""

from __future__ import annotations

from django.db import models


class ExternalApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        SUBMITTED = "SUBMITTED", "Submitted"
        FAILED = "FAILED", "Failed"
        SKIPPED = "SKIPPED", "Skipped"

    class Meta:
        db_table = "external_applications"
        indexes = [
            models.Index(
                fields=["status", "provider", "next_retry_at"]
            ),
        ]

    # Django Application primary key of the originating job.
    application_id = models.IntegerField(null=True, blank=True, db_index=True)
    application_url = models.TextField()
    # URL after tracking params/fragment removal; used for deduplication.
    normalized_url = models.TextField(unique=True)
    provider = models.CharField(max_length=40, db_index=True)
    status = models.CharField(
        max_length=20,
        default=Status.PENDING,
        db_index=True,
        choices=Status.choices,
    )
    attempts = models.PositiveIntegerField(default=0)
    error = models.TextField(null=True, blank=True)
    # Free-form result metadata: confirmation text, field diagnostics.
    metadata_json = models.TextField(default="{}")
    next_retry_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return (
            f"ExternalApplication#{self.id} "
            f"{self.provider} {self.status}"
        )
