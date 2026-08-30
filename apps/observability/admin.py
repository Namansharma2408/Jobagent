"""Admin registration for observability data."""

from __future__ import annotations

from django.contrib import admin

from .models import AuditLog, LLMRun, SystemSetting


@admin.register(LLMRun)
class LLMRunAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "model",
        "purpose",
        "status",
        "latency_ms",
        "tokens_in",
        "tokens_out",
        "created_at",
    )
    list_filter = ("provider", "status")
    search_fields = ("model", "request_id", "error")
    readonly_fields = [f.name for f in LLMRun._meta.fields]

    def has_add_permission(self, request):
        # Runs are written by the agent, never by hand.
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("actor", "action", "entity_type", "entity_id", "created_at")
    list_filter = ("actor", "action")
    search_fields = ("action", "entity_id")
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "updated_at")
    search_fields = ("key", "value")
