"""AppConfig for the knowledge graph."""

from __future__ import annotations

from django.apps import AppConfig


class GraphConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.graph"
    verbose_name = "Knowledge Graph"
