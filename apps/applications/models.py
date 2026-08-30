"""Application models, including human-in-the-loop user questions."""

from __future__ import annotations

from django.db import models


class Application(models.Model):
    class Meta:
        managed = False
        db_table = "applications"
        verbose_name = "application"
        verbose_name_plural = "applications"

    id = models.AutoField(primary_key=True)
    company = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    role = models.CharField(max_length=255, null=True, blank=True)
    location = models.CharField(max_length=255, null=True, blank=True)
    url = models.TextField(null=True, blank=True)
    job_description = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=30, default="discovered", db_index=True
    )
    metadata_json = models.TextField(default="{}")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.company or '?'} — {self.role or '?'}"


class ApplicationQuestion(models.Model):
    class Meta:
        managed = False
        db_table = "application_questions"
        verbose_name = "application question"
        verbose_name_plural = "application questions"
        constraints = [
            models.UniqueConstraint(
                fields=["application", "field_id"],
                name="uq_application_field",
            ),
        ]

    id = models.AutoField(primary_key=True)
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        db_column="application_id",
        related_name="questions",
    )
    field_id = models.CharField(max_length=255)
    question = models.TextField()
    canonical_key = models.CharField(
        max_length=255, null=True, blank=True, db_index=True
    )
    group_name = models.CharField(
        max_length=100, null=True, blank=True, db_index=True
    )
    field_kind = models.CharField(max_length=30, null=True, blank=True)
    required = models.BooleanField(default=True)
    options_json = models.TextField(null=True, blank=True)
    answer = models.TextField(null=True, blank=True)
    answer_source = models.CharField(max_length=30, null=True, blank=True)
    confidence = models.FloatField(default=0.0)
    reasoning = models.TextField(null=True, blank=True)
    graph_fact_ids_json = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=20, default="unresolved", db_index=True
    )
    warnings_json = models.TextField(null=True, blank=True)
    position = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.application_id}:{self.field_id}"


class UserQuestion(models.Model):
    class Meta:
        managed = False
        db_table = "user_questions"
        verbose_name = "user question"
        verbose_name_plural = "user questions"

    id = models.AutoField(primary_key=True)
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        db_column="application_id",
        related_name="user_questions",
        null=True,
        blank=True,
    )
    application_question = models.ForeignKey(
        ApplicationQuestion,
        on_delete=models.SET_NULL,
        db_column="application_question_id",
        related_name="user_questions",
        null=True,
        blank=True,
    )
    question = models.TextField()
    reason = models.TextField(null=True, blank=True)
    required = models.BooleanField(default=True)
    options_json = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=20, default="pending", db_index=True
    )
    answer = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"#{self.id} {self.question[:60]}"
