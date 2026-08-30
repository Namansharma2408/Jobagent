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
        "company",
        "role",
        "location",
        "status",
        "created_at",
        "updated_at",
    )
    list_filter = ("status",)
    search_fields = ("company", "role", "url")
    readonly_fields = ("created_at", "updated_at")
    inlines = [ApplicationQuestionInline]


@admin.register(ApplicationQuestion)
class ApplicationQuestionAdmin(admin.ModelAdmin):
    list_display = (
        "application",
        "field_id",
        "question",
        "answer_source",
        "confidence",
        "status",
        "position",
    )
    list_filter = ("status", "answer_source", "required")
    search_fields = ("question", "answer", "canonical_key")


@admin.register(UserQuestion)
class UserQuestionAdmin(admin.ModelAdmin):
    list_display = (
        "question",
        "application",
        "required",
        "status",
        "answer",
        "created_at",
        "answered_at",
    )
    list_filter = ("status", "required")
    search_fields = ("question", "answer", "reason")
