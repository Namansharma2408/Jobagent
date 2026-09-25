"""Admin registration for notifications and HITL."""

from __future__ import annotations

from django.contrib import admin
from django.utils.html import format_html

from .models import (
    PendingUserQuestion,
    TelegramBotIdentity,
    TelegramUpdate,
)


@admin.register(PendingUserQuestion)
class PendingUserQuestionAdmin(admin.ModelAdmin):
    """
    Primary operational Human-in-the-Loop interface.

    This is the page the user should normally visit when the agent
    requires an answer.
    """

    list_display = (
        "question_token",
        "question_truncated",
        "application_link",
        "answer_type",
        "status_badge",
        "channel",
        "asked_at",
        "answered_at",
    )

    list_filter = (
        "status",
        "answer_type",
        "channel",
        "asked_at",
    )

    search_fields = (
        "question",
        "question_token",
        "application__company",
        "application__role",
    )

    readonly_fields = (
        "question_token",
        "asked_at",
        "answered_at",
        "created_at",
        "updated_at",
        "telegram_user_id",
        "telegram_chat_id",
        "telegram_message_id",
        "telegram_update_id",
    )

    ordering = (
        "-asked_at",
    )

    date_hierarchy = "asked_at"

    actions = (
        "mark_answered",
        "mark_cancelled",
    )

    fieldsets = (
        (
            "Question",
            {
                "fields": (
                    "application",
                    "application_question",
                    "question",
                    "question_token",
                    "reason",
                    "answer_type",
                    "options_json",
                    "required",
                ),
            },
        ),
        (
            "Answer",
            {
                "fields": (
                    "status",
                    "channel",
                    "answer",
                    "raw_user_answer",
                    "normalized_answer",
                ),
            },
        ),
        (
            "Telegram",
            {
                "fields": (
                    "telegram_user_id",
                    "telegram_chat_id",
                    "telegram_message_id",
                    "telegram_update_id",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "asked_at",
                    "answered_at",
                    "created_at",
                    "updated_at",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
    )

    @admin.display(description="Question")
    def question_truncated(self, obj):
        question = obj.question or ""
        return (
            question[:80] + "..."
            if len(question) > 80
            else question
        )

    @admin.display(description="Application")
    def application_link(self, obj):
        if not obj.application:
            return "—"

        from django.urls import reverse

        url = reverse(
            "admin:applications_application_change",
            args=[obj.application.pk],
        )

        return format_html(
            '<a href="{}">#{}</a>',
            url,
            obj.application.pk,
        )

    @admin.display(description="Status")
    def status_badge(self, obj):
        colors = {
            PendingUserQuestion.Status.PENDING: "#f59e0b",
            PendingUserQuestion.Status.ANSWERED: "#22c55e",
            PendingUserQuestion.Status.EXPIRED: "#94a3b8",
            PendingUserQuestion.Status.CANCELLED: "#ef4444",
        }

        color = colors.get(
            obj.status,
            "#94a3b8",
        )

        return format_html(
            (
                '<span style="'
                "display:inline-block;"
                "padding:3px 8px;"
                "border-radius:999px;"
                "font-weight:600;"
                "font-size:11px;"
                "color:{};"
                "border:1px solid {};"
                '">'
                "{}"
                "</span>"
            ),
            color,
            color,
            obj.get_status_display(),
        )

    @admin.action(
        description="Mark selected questions as answered"
    )
    def mark_answered(
        self,
        request,
        queryset,
    ):
        from django.utils import timezone

        count = queryset.filter(
            status=PendingUserQuestion.Status.PENDING
        ).update(
            status=PendingUserQuestion.Status.ANSWERED,
            answered_at=timezone.now(),
        )

        self.message_user(
            request,
            f"Marked {count} question(s) as answered.",
        )

    @admin.action(
        description="Mark selected questions as cancelled"
    )
    def mark_cancelled(
        self,
        request,
        queryset,
    ):
        from django.utils import timezone

        count = queryset.filter(
            status=PendingUserQuestion.Status.PENDING
        ).update(
            status=PendingUserQuestion.Status.CANCELLED,
            answered_at=timezone.now(),
        )

        self.message_user(
            request,
            f"Marked {count} question(s) as cancelled.",
        )


@admin.register(TelegramBotIdentity)
class TelegramBotIdentityAdmin(admin.ModelAdmin):
    """
    Infrastructure/debug information.

    Hidden from normal Admin navigation.
    """

    list_display = (
        "telegram_user_id",
        "telegram_chat_id",
        "telegram_username",
        "telegram_first_name",
        "telegram_last_name",
        "linked_at",
        "is_active",
    )

    list_filter = (
        "is_active",
        "linked_at",
    )

    search_fields = (
        "telegram_user_id",
        "telegram_chat_id",
        "telegram_username",
    )

    readonly_fields = (
        "linked_at",
    )

    ordering = (
        "-linked_at",
    )

    def has_module_permission(self, request):
        return False

    def has_add_permission(self, request):
        return False


@admin.register(TelegramUpdate)
class TelegramUpdateAdmin(admin.ModelAdmin):
    """
    Telegram webhook audit records.

    Hidden from normal Admin navigation.
    """

    list_display = (
        "update_id",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "update_id",
    )

    ordering = (
        "-update_id",
    )

    readonly_fields = (
        "update_id",
        "status",
        "created_at",
    )

    def has_module_permission(self, request):
        return False

    def has_add_permission(self, request):
        return False