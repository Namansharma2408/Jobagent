"""Admin registration for applications."""

from __future__ import annotations

from django.contrib import admin

from .models import Application, ApplicationQuestion, UserQuestion


class ApplicationQuestionInline(admin.TabularInline):
    model = ApplicationQuestion
    extra = 0
    show_change_link = True


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company",
        "role",
        "location",
        "status",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "company",
        "role",
        "location",
        "url",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-updated_at",
    )

    date_hierarchy = "created_at"

    inlines = (
        ApplicationQuestionInline,
    )


@admin.register(ApplicationQuestion)
class ApplicationQuestionAdmin(admin.ModelAdmin):
    """
    Application questions are normally viewed through an Application.

    Keep the admin registration available for direct debugging, but hide
    the model from the main Admin navigation.
    """

    list_display = (
        "application",
        "field_id",
        "question",
        "answer_source",
        "confidence",
        "status",
        "position",
    )

    list_filter = (
        "status",
        "answer_source",
        "required",
    )

    search_fields = (
        "question",
        "answer",
        "canonical_key",
        "field_id",
    )

    ordering = (
        "application",
        "position",
    )

    def has_module_permission(self, request):
        return False

    def has_add_permission(self, request):
        return False


@admin.register(UserQuestion)
class UserQuestionAdmin(admin.ModelAdmin):
    """
    Internal user-question records.

    Operational HITL should use PendingUserQuestion instead, so this model
    is intentionally hidden from the main Admin navigation.
    """

    list_display = (
        "question",
        "application",
        "required",
        "status",
        "answer",
        "created_at",
        "answered_at",
    )

    list_filter = (
        "status",
        "required",
        "created_at",
    )

    search_fields = (
        "question",
        "answer",
        "reason",
    )

    ordering = (
        "-created_at",
    )

    def has_module_permission(self, request):
        return False

    def has_add_permission(self, request):
        return False