"""Email Discovery App Configuration."""

from __future__ import annotations

from django.apps import AppConfig


class EmailDiscoveryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.email_discovery"
    verbose_name = "Email Discovery & Enrichment"

    def ready(self) -> None:
        # Import signals if any
        pass