"""App configuration for the configs domain app."""

from __future__ import annotations

from django.apps import AppConfig


class ConfigsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.configs"

    def ready(self) -> None:
        # Inject the active JobAgent configuration into the Django admin
        # index context so the dashboard's "Active Configuration" panel
        # renders server-side (no JavaScript dependency for first paint).
        # Live JS refresh continues to overwrite these values.
        from django.contrib import admin

        if getattr(admin.site.index, "_jobagent_config_injected", False):
            return

        original_index = admin.site.index

        def index(request, extra_context=None):
            context = dict(extra_context or {})
            try:
                from apps.configs.models import JobAgentConfig

                config = JobAgentConfig.get_config()
                context["jobagent_config"] = {
                    "location": config.location,
                    "remote_display": (
                        "Enabled" if config.remote_only else "Disabled"
                    ),
                    "easy_apply_display": (
                        "Enabled" if config.easy_apply_only else "Disabled"
                    ),
                    "auto_submit_display": (
                        "Enabled" if config.auto_submit else "Disabled"
                    ),
                    "max_applications_per_run": (
                        config.max_applications_per_run
                    ),
                    "max_attempts_per_run": config.max_attempts_per_run,
                    "keywords": list(config.keywords or []),
                }
            except Exception:
                # Never break the admin index if the database is not
                # migrated yet; the template falls back to placeholders
                # and the dashboard JS fills values in.
                pass
            return original_index(request, extra_context=context)

        index._jobagent_config_injected = True
        admin.site.index = index
