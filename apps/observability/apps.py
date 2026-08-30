"""AppConfig for LLM runs, audit logs and system settings."""

from __future__ import annotations

from django.apps import AppConfig


class ObservabilityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.observability"
    verbose_name = "Observability"
