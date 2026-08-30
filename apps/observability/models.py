"""Observability models: LLM runs, audit log, system settings."""

from __future__ import annotations

from django.db import models


class LLMRun(models.Model):
    class Meta:
        managed = False
        db_table = "llm_runs"
        verbose_name = "LLM run"
        verbose_name_plural = "LLM runs"

    id = models.AutoField(primary_key=True)
    provider = models.CharField(max_length=30, db_index=True)
    model = models.CharField(max_length=100)
    purpose = models.CharField(max_length=100, null=True, blank=True)
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.SET_NULL,
        db_column="application_id",
        related_name="llm_runs",
        null=True,
        blank=True,
    )
    request_id = models.CharField(max_length=64, null=True, blank=True)
    latency_ms = models.IntegerField(null=True)
    status = models.CharField(max_length=20, db_index=True)
    error = models.TextField(null=True, blank=True)
    tokens_in = models.IntegerField(null=True)
    tokens_out = models.IntegerField(null=True)
    created_at = models.DateTimeField(db_index=True, auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.provider}/{self.model} {self.status}"


class AuditLog(models.Model):
    class Meta:
        managed = False
        db_table = "audit_log"
        verbose_name = "audit entry"
        verbose_name_plural = "audit entries"

    id = models.AutoField(primary_key=True)
    actor = models.CharField(max_length=50, default="system")
    action = models.CharField(max_length=100, db_index=True)
    entity_type = models.CharField(max_length=50, null=True, blank=True)
    entity_id = models.CharField(max_length=64, null=True, blank=True)
    # Plain integer reference (no FK in the legacy schema either).
    application_id = models.IntegerField(null=True, db_index=True)
    details_json = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(db_index=True, auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.actor}: {self.action}"


class SystemSetting(models.Model):
    class Meta:
        managed = False
        db_table = "system_settings"
        verbose_name = "system setting"
        verbose_name_plural = "system settings"

    key = models.CharField(max_length=100, primary_key=True)
    value = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.key
