"""Management command to run Telegram long polling (getUpdates).

Usage:
    python manage.py telegram_poll

Calls Telegram's getUpdates method in a loop, processing updates
through the same inbound processing service as the webhook.

Note:
    - Do not use this and the webhook simultaneously.
    - Telegram explicitly treats webhook and polling as mutually exclusive
      update-delivery modes.
    - Use this for development/local testing only.

The update processing logic is shared with the webhook.
"""

from django.core.management.base import BaseCommand
import time

import requests

from django.utils import timezone

from apps.notifications.models import PendingUserQuestion, TelegramBotIdentity
import os
import re
import logging

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"


def get_updates(offset=None, timeout=30):
    """Get updates from Telegram getUpdates API."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    url = f"{TELEGRAM_API_BASE}/bot{token}/getUpdates"
    params = {"timeout": timeout, "allowed_updates": ["message"]}
    if offset is not None:
        params["offset"] = offset

    try:
        response = requests.get(url, params=params, timeout=timeout + 10)
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            return data["result"]
        else:
            return []
    except Exception as exc:
        logger.error("getUpdates error: %s", exc)
        return []


class Command(BaseCommand):
    help = "Run Telegram long polling to process inbound updates"

    def add_arguments(self, parser):
        parser.add_argument(
            "--offset",
            type=int,
            default=None,
            help="Start offset for getUpdates (usually None for fresh start)",
        )
        parser.add_argument(
            "--poll-timeout",
            type=int,
            default=30,
            help="Poll timeout in seconds (default: 30, for long polling)",
        )
        parser.add_argument(
            "--max-updates",
            type=int,
            default=0,
            help="Maximum number of updates to process before stopping (0 = run indefinitely)",
        )

    def handle(self, *args, **options):
        offset = options.get("offset")
        poll_timeout = options.get("poll_timeout")
        max_updates = options.get("max_updates")

        self.stdout.write("Telegram long polling started\n")
        self.stdout.write("=" * 40 + "\n")
        self.stdout.write("Press Ctrl+C to stop\n\n")

        updates_processed = 0

        try:
            while True:
                # Reset offset if None (fresh start)
                if offset is None:
                    offset = 0

                updates = get_updates(offset=offset, timeout=poll_timeout)

                if not updates:
                    pass
                else:
                    for update in updates:
                        update_id = update.get("update_id")
                        if not update_id:
                            continue

                        # Deduplication check (update_id is the PK: the
                        # first worker to insert wins, the loser skips).
                        from apps.notifications.models import TelegramUpdate as TU

                        _, created = TU.objects.get_or_create(
                            update_id=update_id,
                            defaults={"status": TU.Status.SKIPPED},
                        )
                        if not created:
                            # Already processed, skip but advance offset
                            offset = update_id + 1
                            continue

                        # Process the update through the same service
                        self._process_telegram_update(update)

                        # Advance offset
                        offset = update_id + 1

                        updates_processed += 1

                        # Check max updates limit
                        if max_updates > 0 and updates_processed >= max_updates:
                            self.stdout.write(
                                f"Processed {updates_processed} updates. Stopping.\n"
                            )
                            return

                # Small pause between cycles if no updates
                if not updates:
                    time.sleep(0.5)

        except KeyboardInterrupt:
            self.stdout.write("\nLong polling stopped by user.\n")
        except Exception as e:
            self.stderr.write(f"\n✗ Long polling error: {e}\n")
            import traceback
            traceback.print_exc()

    def _process_telegram_update(self, update):
        """Process a single Telegram update through the inbound pipeline.

        This mirrors the webhook processing logic.
        """
        from apps.notifications.models import TelegramUpdate as TU

        def _mark(uid, status):
            TU.objects.filter(update_id=uid).update(status=status)

        update_id = update.get("update_id")
        message = update.get("message")

        if not message:
            logger.info("Update %s is not a message update, skipping", update_id)
            _mark(update_id, TU.Status.SKIPPED)
            return

        from_user = message.get("from", {})
        chat = message.get("chat", {})
        text = message.get("text", "")
        telegram_message_id = message.get("message_id", 0)

        telegram_user_id = from_user.get("id")
        telegram_chat_id = chat.get("id")

        if not telegram_user_id or not telegram_chat_id:
            logger.warning("Update %s missing user_id or chat_id", update_id)
            _mark(update_id, TU.Status.MISSING_IDENTITY)
            return

        # Authorization boundary: TELEGRAM_ALLOWED_USER_ID wins when set,
        # otherwise require a database-bound Telegram identity.
        telegram_allowed_user_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID")
        env_authorized = False
        if telegram_allowed_user_id:
            try:
                allowed_id = int(telegram_allowed_user_id)
            except ValueError:
                allowed_id = None
            if allowed_id is not None:
                if telegram_user_id != allowed_id:
                    logger.warning(
                        "Unauthorized user %d attempting to interact",
                        telegram_user_id,
                    )
                    _mark(update_id, TU.Status.UNAUTHORIZED)
                    return
                env_authorized = True
        if not env_authorized:
            try:
                TelegramBotIdentity.objects.get(
                    telegram_user_id=telegram_user_id,
                    is_active=True,
                )
            except TelegramBotIdentity.DoesNotExist:
                logger.warning(
                    "Unauthorized user %d attempting to interact", telegram_user_id
                )
                _mark(update_id, TU.Status.UNAUTHORIZED)
                return

        # Extract question token
        question_token = None
        tokens = re.findall(r"Q-[A-Z0-9]+", text)
        if tokens:
            question_token = tokens[0]

        raw_answer = text.strip()

        logger.info(
            "Processing message from user %d chat %d: text='%s' token=%s",
            telegram_user_id,
            telegram_chat_id,
            raw_answer[:80] if raw_answer else "",
            question_token,
        )

        # Look up pending question
        pending_question = PendingUserQuestion.objects.filter(
            telegram_user_id=telegram_user_id,
            telegram_chat_id=telegram_chat_id,
            status=PendingUserQuestion.Status.PENDING,
        ).order_by("-asked_at").first()

        if not pending_question:
            logger.info("No pending question for user %d chat %d", telegram_user_id, telegram_chat_id)
            _mark(update_id, TU.Status.NO_PENDING_QUESTION)
            return

        # Validate answer
        from apps.notifications.webhook import _validate_answer, _normalize_stored_answer

        is_valid, validation_error = _validate_answer(
            pending_question.answer_type,
            pending_question.options_json,
            raw_answer,
        )

        if not is_valid:
            logger.warning("Invalid answer for question %s: %s", pending_question.question_token, validation_error)
            pending_question.raw_user_answer = raw_answer
            pending_question.normalized_answer = _normalize_stored_answer(
                pending_question.answer_type, raw_answer
            )
            pending_question.save(
                update_fields=["raw_user_answer", "normalized_answer"]
            )
            _mark(update_id, TU.Status.INVALID_ANSWER)
            return

        # Store the answer BEFORE marking the application ready, so a
        # resume failure can never lose the user's answer.
        pending_question.raw_user_answer = raw_answer
        pending_question.normalized_answer = _normalize_stored_answer(
            pending_question.answer_type, raw_answer
        )
        pending_question.answered_at = timezone.now()
        pending_question.status = PendingUserQuestion.Status.ANSWERED
        pending_question.telegram_message_id = telegram_message_id
        pending_question.telegram_update_id = update_id
        pending_question.save()

        # Reuse the answer: exact-question memory + canonical intent fact.
        from apps.forms.answer_learning import learn_from_pending_question

        learn_from_pending_question(pending_question)

        # Mark application ready to resume
        try:
            from apps.applications.services import mark_application_ready_to_resume

            mark_application_ready_to_resume(
                application_id=pending_question.application_id,
            )
        except Exception:
            logger.exception(
                "Error marking application ready to resume for question %s",
                pending_question.question_token,
            )

        _mark(update_id, TU.Status.ANSWERED)

        logger.info("Answer stored for question %s (length=%d)", pending_question.question_token, len(str(raw_answer or "")))
