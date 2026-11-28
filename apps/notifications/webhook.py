"""Telegram Bot webhook endpoint for JobAgent inbound message processing.

Receives Telegram webhook POST requests, validates the secret token,
extracts user answers, and stores them in the pending question model.

Security model:
  Telegram secret-token validation (X-Telegram-Bot-Api-Secret-Token header)
  Sender identity validation (TELEGRAM_ALLOWED_USER_ID or database binding)
  Question token validation and deduplication
  update_id based idempotency
"""

from __future__ import annotations

import json
import logging
import os
import re

from django.http import HttpResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils.crypto import constant_time_compare
from django.utils import timezone

from apps.notifications.models import PendingUserQuestion, TelegramBotIdentity

logger = logging.getLogger(__name__)


def _verify_telegram_signature(
    request,
    webhook_secret: str,
) -> bool:
    """Verify the Telegram request secret token.

    Telegram sends the X-Telegram-Bot-Api-Secret-Token header when a secret
    is configured via setWebhook. Use constant-time comparison to avoid timing
    attacks.
    """
    signature = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if not signature:
        logger.warning("[telegram] missing X-Telegram-Bot-Api-Secret-Token header")
        return False

    if not constant_time_compare(signature, webhook_secret):
        logger.warning(
            "[telegram] secret token mismatch: got %s, expected %s",
            signature[:4] if signature else None,
            webhook_secret[:4],
        )
        return False

    return True


def _extract_question_token(body_text: str) -> str | None:
    """Extract a Question ID token from the message body.

    Accepts formats like:
        Q-8F32A1
        Q-8F32A1 Yes
        Yes (when exactly one pending question exists for the user)

    Returns the token if found, None otherwise.
    """
    # Look for Q- followed by alphanumeric token
    tokens = re.findall(r"Q-[A-Z0-9]+", body_text)
    if tokens:
        return tokens[0]

    # No Q- token found - handled by the caller with deduplication logic
    return None


def _validate_answer(
    answer_type: str | None,
    options_json: str | None,
    raw_answer: str,
) -> tuple[bool, str]:
    """Validate a user's answer against the question's answer type and options.

    Returns:
        (is_valid, error_message) tuple.
    """
    choices = []
    if options_json:
        try:
            import json

            choices = json.loads(options_json)
        except (json.JSONDecodeError, TypeError):
            choices = []

    # Answer type validation
    if answer_type == "single_choice" or not answer_type:
        # If options are available, validate against them
        if choices:
            choice_strs = [str(c) for c in choices]
            if raw_answer.strip() not in choice_strs:
                # Try numeric index
                try:
                    idx = int(raw_answer.strip())
                    if 1 <= idx <= len(choices):
                        return True, ""
                    # Check if the user replied with the choice text
                    if raw_answer.strip() in choice_strs:
                        return True, ""
                except ValueError:
                    pass
                return False, (
                    f"Invalid choice. Available: {', '.join(choice_strs[:5])}"
                    + ("..." if len(choice_strs) > 5 else "")
                )
            return True, ""
        # No options but single_choice type - accept any non-empty answer
        if not raw_answer.strip():
            return False, "Answer required"
        return True, ""

    if answer_type == "boolean":
        lowered = raw_answer.strip().lower()
        if lowered in ("yes", "true", "1", "no", "false", "0"):
            return True, ""
        return False, "Please reply with Yes/No or 1/0"

    if answer_type == "integer":
        try:
            int(raw_answer.strip())
            return True, ""
        except ValueError:
            return False, "Please enter a valid integer (number of years, etc.)"

    if answer_type == "number":
        try:
            float(raw_answer.strip())
            return True, ""
        except ValueError:
            return False, "Please enter a valid number"

    if answer_type == "text":
        if not raw_answer.strip():
            return False, "Answer required"
        return True, ""

    if answer_type == "multi_choice":
        if choices:
            # Accept comma-separated or space-separated choices
            picked = [c.strip() for c in raw_answer.replace(",", " ").split() if c.strip()]
            valid_choices = [str(c) for c in choices]
            for p in picked:
                if p not in valid_choices:
                    return False,
                    f"Invalid choice. Available: {', '.join(valid_choices[:5])}" + (
                        "..." if len(valid_choices) > 5 else ""
                    )
            return True, ""
        if not raw_answer.strip():
            return False, "Answer required"
        return True, ""

    # Unknown answer type - accept any non-empty answer
    if not raw_answer.strip():
        return False, "Answer required"
    return True, ""


def _normalize_stored_answer(answer_type: str | None, raw_answer: str) -> str:
    """Normalize a raw answer for storage without destroying the original.

    The raw answer is preserved as-is; this creates a simple normalized version
    for querying/classification purposes.
    """
    if answer_type == "integer" or answer_type == "number":
        # Extract first contiguous number sequence
        m = re.search(r"-?\d+(?:\.\d+)?", raw_answer)
        if m:
            return m.group(0)
    elif answer_type == "boolean":
        lowered = raw_answer.strip().lower()
        if lowered in ("yes", "true", "1"):
            return "1"
        if lowered in ("no", "false", "0"):
            return "0"
    elif answer_type == "single_choice":
        # Extract the choice number if present
        m = re.search(r"\b([1-9]\d*)\b", raw_answer)
        if m:
            return m.group(1)

    # Default: return the raw answer trimmed, preserved as source of truth
    return raw_answer.strip()


def _get_pending_question_for_telegram(
    telegram_user_id: int,
    telegram_chat_id: int,
) -> PendingUserQuestion | None:
    """Find a pending question for a Telegram user/chat.

    Returns the most recent pending question, or None if none exists.
    If multiple pending questions exist, returns None and the caller
    should ask the user to include the Question ID.
    """
    questions = (
        PendingUserQuestion.objects.filter(
            telegram_user_id=telegram_user_id,
            telegram_chat_id=telegram_chat_id,
            status=PendingUserQuestion.Status.PENDING,
        )
        .order_by("-asked_at")
        .all()
    )

    if not questions:
        return None

    if len(questions) == 1:
        return questions[0]

    # Multiple pending questions - ask user to include Question ID
    logger.info(
        "[telegram] multiple pending questions for user %d chat %d: %d found",
        telegram_user_id,
        telegram_chat_id,
        len(questions),
    )
    return None


@csrf_exempt
@require_POST
def telegram_webhook(request):
    """Telegram Bot inbound webhook endpoint.

    POST /api/webhooks/telegram/

    Expected JSON payload from Telegram's webhook:
        - update_id
        - message (if present):
            - from:
                - id - Telegram user ID
                - is_bot
                - first_name
                - last_name
                - username
            - chat:
                - id - Telegram chat ID
                - type
                - first_name
                - last_name
                - username
            - text - Message text
            - message_id - Telegram message ID
            - date - Unix timestamp

    Security:
      - CSRF exempt (server-to-server Telegram webhook)
      - X-Telegram-Bot-Api-Secret-Token validation
      - Sender identity validation against TELEGRAM_ALLOWED_USER_ID or
        database-bound Telegram identity
      - Question token validation and deduplication
      - update_id based idempotency
    """
    # 1. Validate Telegram secret token
    from django.conf import settings

    webhook_secret = (
        os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
        if hasattr(os.environ, "get")
        else getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")
    )

    # Also check settings object as fallback
    if not webhook_secret:
        webhook_secret = getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or ""

    if not _verify_telegram_signature(request, webhook_secret):
        return HttpResponseForbidden("Invalid Telegram secret token")

    # 2. Parse the update JSON body
    try:
        update_data = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        logger.exception("[telegram] invalid JSON body")
        return HttpResponseBadRequest("Invalid JSON")

    logger.info(
        "[telegram] inbound update received, update_id=%s",
        update_data.get("update_id"),
    )

    # 3. Validate update shape and extract message
    update_id = update_data.get("update_id")
    if not update_id:
        logger.warning("[telegram] update missing update_id")
        return HttpResponseBadRequest("Missing update_id")

    # Deduplication: check if this update_id was already processed.
    # get_or_create under a row-level guarantee (update_id is the PK) so
    # two concurrent deliveries cannot both process the same update.
    from apps.notifications.models import TelegramUpdate

    _, created = TelegramUpdate.objects.get_or_create(
        update_id=update_id,
        defaults={"status": TelegramUpdate.Status.SKIPPED},
    )
    if not created:
        logger.info(
            "[telegram] duplicate update_id %s already processed",
            update_id,
        )
        # Still return 200 to acknowledge, but don't re-process
        return HttpResponse("OK")

    def _mark(status: str) -> None:
        TelegramUpdate.objects.filter(update_id=update_id).update(status=status)

    # Extract message from update
    message = update_data.get("message")
    if not message:
        # Update might be callback_query, inline_query, etc.
        # For now, only handle message updates
        logger.info(
            "[telegram] update %s is not a message update, skipping",
            update_id,
        )
        # Placeholder row already records skipped status.
        return HttpResponse("OK")

    # 4. Extract sender identity
    from_user = message.get("from", {})
    chat = message.get("chat", {})
    text = message.get("text", "")
    telegram_message_id = message.get("message_id", 0)

    telegram_user_id = from_user.get("id")
    telegram_chat_id = chat.get("id")
    from_user.get("username")
    from_user.get("first_name")
    from_user.get("last_name")

    if not telegram_user_id or not telegram_chat_id:
        logger.warning(
            "[telegram] update %s missing user_id or chat_id",
            update_id,
        )
        _mark(TelegramUpdate.Status.MISSING_IDENTITY)
        return HttpResponse("OK")

    # 5. Validate sender identity
    # TELEGRAM_ALLOWED_USER_ID is the authorization boundary when set:
    # only that Telegram user ID may interact. Otherwise fall back to
    # the database-bound Telegram identity.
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
                    "[telegram] unauthorized user %d (allowed: %d)",
                    telegram_user_id,
                    allowed_id,
                )
                # Still return 200 to avoid revealing authorization state.
                _mark(TelegramUpdate.Status.UNAUTHORIZED)
                return HttpResponse("OK")
            env_authorized = True
    if not env_authorized:
        # Check if there's a bound Telegram identity for this bot
        # (required when TELEGRAM_ALLOWED_USER_ID is not set)
        try:
            TelegramBotIdentity.objects.get(
                telegram_user_id=telegram_user_id,
                is_active=True,
            )
        except TelegramBotIdentity.DoesNotExist:
            # No authorized user - reject
            logger.warning(
                "[telegram] unauthorized user %d attempting to interact",
                telegram_user_id,
            )
            # Still return 200 to avoid revealing whether the user is authorized
            _mark(TelegramUpdate.Status.UNAUTHORIZED)
            return HttpResponse("OK")

    # 6. Extract question token from user's message
    question_token = _extract_question_token(text)
    raw_answer = text.strip()

    logger.info(
        "[telegram] message from user %d chat %d: text='%s' token=%s",
        telegram_user_id,
        telegram_chat_id,
        raw_answer[:80] if raw_answer else "",
        question_token,
    )

    # 7. Look up pending question for this Telegram user/chat
    pending_question = _get_pending_question_for_telegram(
        telegram_user_id,
        telegram_chat_id,
    )

    if not pending_question:
        logger.info(
            "[telegram] no pending question for user %d chat %d",
            telegram_user_id,
            telegram_chat_id,
        )
        # No active question - could be an old message or wrong state
        # Return success but don't process
        # Update the placeholder idempotency row (no question to answer)
        _mark(TelegramUpdate.Status.NO_PENDING_QUESTION)
        return HttpResponse("OK")

    # 8. Check for token mismatch - if user didn't include the Question ID
    # and there are multiple pending questions, we need to ask for it
    if question_token is None and pending_question.is_active:
        # User replied without a Question ID
        # If exactly one pending question, we can convenience-resolve
        # If multiple, we must ask for the ID
        pending_count = PendingUserQuestion.objects.filter(
            telegram_user_id=telegram_user_id,
            telegram_chat_id=telegram_chat_id,
            status=PendingUserQuestion.Status.PENDING,
        ).count()

        if pending_count > 1:
            # Multiple pending questions - ask for Question ID
            response_text = (
                f"I have multiple pending JobAgent questions.\n\n"
                f"Please include the Question ID.\n\n"
                f"Example:\n"
                f"Q-{pending_question.question_token} Yes"
            )
            return HttpResponse(response_text)

    # 9. Validate the answer based on question answer_type and options
    is_valid, validation_error = _validate_answer(
        pending_question.answer_type,
        pending_question.options_json,
        raw_answer,
    )

    if not is_valid:
        logger.warning(
            "[telegram] invalid answer for question %s: %s",
            pending_question.question_token,
            validation_error,
        )
        # Store the rejection and keep PENDING so the user's answer is
        # never lost on Telegram failure paths.
        pending_question.raw_user_answer = raw_answer
        pending_question.normalized_answer = _normalize_stored_answer(
            pending_question.answer_type, raw_answer
        )
        pending_question.save(
            update_fields=["raw_user_answer", "normalized_answer"]
        )

        # Record the update
        _mark(TelegramUpdate.Status.INVALID_ANSWER)
        return HttpResponse("OK")

    # 10. Store the answer in the pending question.
    # The answer is persisted BEFORE marking the application ready, so a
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

    # Never log the answer itself: it is applicant personal data.
    logger.info(
        "[telegram] answer stored for question %s (length=%d)",
        pending_question.question_token,
        len(str(raw_answer or "")),
    )

    # Reuse the answer: exact-question memory + canonical intent fact.
    from apps.forms.answer_learning import learn_from_pending_question

    learn_from_pending_question(pending_question)

    # 11. Mark application as ready to resume
    # Import here to avoid circular imports
    from apps.applications.services import mark_application_ready_to_resume

    try:
        mark_application_ready_to_resume(
            application_id=pending_question.application_id,
        )
    except Exception:
        logger.exception(
            "[telegram] error marking application ready to resume for question %s",
            pending_question.question_token,
        )

    # 12. Record the update as processed
    _mark(TelegramUpdate.Status.ANSWERED)

    return HttpResponse("OK")
