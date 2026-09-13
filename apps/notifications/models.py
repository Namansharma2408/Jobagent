"""Models for JobAgent human-in-the-loop tracking.

Telegram-only pending question model (Twilio/WhatsApp removed in
Phase 4 of the architecture cleanup).

Database table: notifications_pending_user_question
"""

from __future__ import annotations

from django.db import models
from django.utils import timezone


def get_channel_choices():
    """Return channel choices for the pending question model."""
    return [("telegram", "Telegram Bot")]


class PendingUserQuestion(models.Model):
    """A pending user question that requires human interaction.

    Telegram-only. Links to the existing ApplicationQuestion model
    when available, but maintains its own state for the
    human-in-the-loop workflow.

    Database table: notifications_pending_user_question
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ANSWERED = "answered", "Answered"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    class AnswerType(models.TextChoices):
        TEXT = "text", "Text (free form)"
        INTEGER = "integer", "Integer"
        NUMBER = "number", "Number (decimal)"
        BOOLEAN = "boolean", "Yes/No boolean"
        SINGLE_CHOICE = "single_choice", "Single choice from options"
        MULTI_CHOICE = "multi_choice", "Multiple choices from options"
        DATE = "date", "Date"
        DURATION = "duration", "Duration"

    id = models.AutoField(primary_key=True)

    # Link to the original application question if available
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="application_id",
        related_name="pending_user_questions",
    )
    application_question = models.ForeignKey(
        "applications.ApplicationQuestion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="application_question_id",
        related_name="pending_user_questions",
    )

    # The question text as presented to the user
    question = models.TextField()

    # Unique stable token for this question
    question_token = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text="Stable token like Q-8F32A1 for user to reply with",
    )

    # Answer classification
    answer_type = models.CharField(
        max_length=20,
        choices=AnswerType.choices,
        default=AnswerType.TEXT,
        db_index=True,
    )

    # Optional multiple-choice options (stored as JSON)
    options_json = models.TextField(null=True, blank=True)

    # State tracking
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    # Channel - communication transport used (telegram only)
    channel = models.CharField(
        max_length=20,
        choices=get_channel_choices,
        default="telegram",
        db_index=True,
        help_text="Telegram",
    )

    # Telegram-specific identity
    telegram_user_id = models.BigIntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Telegram numeric user ID",
    )
    telegram_chat_id = models.BigIntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Telegram numeric chat ID",
    )
    telegram_message_id = models.BigIntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Telegram message ID of the outbound message",
    )
    telegram_update_id = models.BigIntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Telegram update ID for idempotency",
    )

    # Raw and normalized answers
    raw_user_answer = models.TextField(
        null=True,
        blank=True,
        help_text="User's answer exactly as received",
    )
    normalized_answer = models.TextField(
        null=True,
        blank=True,
        help_text="Normalized version of the answer for querying",
    )

    # Timestamps
    asked_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "notifications_pending_user_question"
        ordering = ["-asked_at"]
        indexes = [
            models.Index(fields=["status", "channel"]),
            models.Index(fields=["question_token"]),
            models.Index(fields=["status", "asked_at"]),
            models.Index(fields=["telegram_user_id", "channel"]),
            models.Index(fields=["telegram_update_id"]),
        ]

    def __str__(self) -> str:
        token_prefix = f"Q-{self.question_token}"
        question_pref = self.question[:40] if self.question else ""
        if self.channel == "telegram" and self.telegram_chat_id:
            return f"{token_prefix} {question_pref} → chat{self.telegram_chat_id}"
        return f"{token_prefix} {question_pref} → {self.channel}"

    @property
    def is_active(self) -> bool:
        """Return True if the question is in PENDING status."""
        return self.status == self.Status.PENDING

    @property
    def time_asked(self) -> str:
        """Human-readable time since question was asked."""
        delta = timezone.now() - self.asked_at
        if delta.days > 0:
            return f"{delta.days} day{'s' if delta.days != 1 else ''} ago"
        seconds = delta.seconds
        if seconds < 60:
            return f"{seconds} second{'s' if seconds != 1 else ''} ago"
        if seconds < 3600:
            minutes = seconds // 60
            return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"

    @property
    def is_telegram(self) -> bool:
        """Check if this question uses Telegram channel."""
        return self.channel == "telegram"


class TelegramBotIdentity(models.Model):
    """Stores the linked Telegram bot identity for a JobAgent account.

    This model tracks which Telegram user/chat is authorized to
    interact with JobAgent through the bot.
    """

    telegram_user_id = models.BigIntegerField(primary_key=True)
    telegram_chat_id = models.BigIntegerField(db_index=True, null=True, blank=True)
    telegram_username = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        help_text="Snapshot of Telegram username at link time",
    )
    telegram_first_name = models.CharField(
        max_length=64,
        null=True,
        blank=True,
    )
    telegram_last_name = models.CharField(
        max_length=64,
        null=True,
        blank=True,
    )
    linked_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "notifications_telegram_identity"
        verbose_name = "Telegram Bot Identity"
        verbose_name_plural = "Telegram Bot Identities"
        indexes = [
            models.Index(fields=["telegram_user_id"]),
        ]

    def __str__(self) -> str:
        return f"Telegram user {self.telegram_user_id} (chat {self.telegram_chat_id})"


class TelegramUpdate(models.Model):
    """Idempotency record for inbound Telegram updates.

    One row per Telegram ``update_id``. The webhook/poll writes the row
    when the update is first seen; a duplicate ``update_id`` is answered
    with 200 OK and never re-processed, so duplicate deliveries cannot
    create duplicate answers or resume jobs.

    Database table: notifications_telegram_update
    """

    class Status(models.TextChoices):
        SKIPPED = "skipped", "Skipped (non-message update)"
        MISSING_IDENTITY = "missing_identity", "Missing user/chat identity"
        UNAUTHORIZED = "unauthorized", "Unauthorized sender"
        NO_PENDING_QUESTION = "no_pending_question", "No pending question"
        INVALID_ANSWER = "invalid_answer", "Invalid answer (kept pending)"
        ANSWERED = "answered", "Answered"

    update_id = models.BigIntegerField(primary_key=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_telegram_update"
        ordering = ["-update_id"]

    def __str__(self) -> str:
        return f"update {self.update_id} → {self.status}"