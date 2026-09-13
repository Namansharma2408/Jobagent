"""Service layer for application lifecycle and human-in-the-loop workflow.

Provides shared functions for both the application runner and the Telegram
webhook so that pending question creation, answer handling, and application
state management are consistent across both code paths.
"""

from __future__ import annotations

import json
import secrets
import string
from dataclasses import dataclass
from django.db import transaction
from django.utils import timezone

from apps.applications.models import Application
from apps.notifications.models import PendingUserQuestion


@dataclass
class ResumeCheckpoint:
    """A safe checkpoint for resuming application execution after HITL.

    Do NOT serialize live Playwright objects.  Store only serializable
    data that the worker can use to reopen the application at the right
    page/form and fill the newly-available answer.
    """

    application_id: int
    question_token: str | None = None
    form_snapshot: dict | None = None
    answer: str | None = None
    answered_at: timezone.datetime | None = None
    status: str | None = None


def mark_application_ready_to_resume(application_id: int) -> None:
    """Mark an application as READY_TO_RESUME after a HITL question is answered.

    This is called by the Telegram webhook (or poll) after a user's answer
    has been validated and stored in the PendingUserQuestion model.

    The application state is set to ``"ready_to_resume"`` so that the
    worker can pick up the application and continue execution from the
    saved checkpoint.

    Args:
        application_id: The ID of the application to mark ready.
    """
    try:
        application = Application.objects.get(id=application_id)
        application.status = "ready_to_resume"
        application.save(update_fields=["status", "updated_at"])
    except Application.DoesNotExist:
        pass


def mark_application_waiting_for_user(application_id: int) -> None:
    """Mark an application as WAITING_FOR_USER when a HITL question is presented.

    This should be called within the same transaction that creates the
    ``PendingUserQuestion``.  The application state is set to
    ``"waiting_for_user"`` so that the automation knows it must pause and
    await human input.

    Transaction ordering (per the requirements):
        1. DB state/checkpoint persisted (PendingUserQuestion created).
        2. application becomes WAITING_FOR_USER.
        3. transaction commits.
        4. Telegram notification is sent (outside this function).

    Args:
        application_id: The ID of the application to mark waiting.
    """
    try:
        application = Application.objects.get(id=application_id)
        application.status = "waiting_for_user"
        application.save(update_fields=["status", "updated_at"])
    except Application.DoesNotExist:
        pass


def request_user_answer(
    application_id: int,
    question_token: str,
    question_text: str,
    answer_type: str,
    options: list | None = None,
    application_question_field_id: str | None = None,
) -> PendingUserQuestion:
    """Create a pending user question and mark the application as WAITING_FOR_USER.

    Transaction ordering:
        1. DB state/checkpoint persisted (PendingUserQuestion created).
        2. application becomes WAITING_FOR_USER.
        3. transaction commits.
        4. Telegram notification is sent (outside this function).

    Both the application execution path and the Telegram webhook should use
    this service so that state management is consistent.

    Args:
        application_id: The ID of the application owning the question.
        question_token: A stable token (e.g. ``Q-8F32A1``) for the user to
            reply with.
        question_text: The exact question text as presented to the user.
        answer_type: One of the ``AnswerType`` choices (text, integer, boolean,
            single_choice, multi_choice, date, duration).
        options: Optional list of choice strings (for single_choice / multi_choice).
        application_question_field_id: Optional identifier of the form field.

    Returns:
        The created ``PendingUserQuestion`` instance.

    Raises:
        django.db.IntegrityError: if the token collides (caller retries).
    """
    with transaction.atomic():
        pending_question = PendingUserQuestion.objects.create(
            application_id=application_id,
            question_token=question_token,
            question=question_text,
            answer_type=answer_type,
            options_json=json.dumps(options) if options else None,
            status=PendingUserQuestion.Status.PENDING,
            channel="telegram",
            application_question_id=application_question_field_id,
        )

        mark_application_waiting_for_user(application_id)

    return pending_question


def request_user_answer_auto_token(
    application_id: int,
    question_text: str,
    answer_type: str,
    options: list | None = None,
    application_question_field_id: str | None = None,
    *,
    max_retries: int = 5,
) -> PendingUserQuestion:
    """Create a pending question, generating a collision-safe token.

    Retries with a fresh token on unique-constraint collision so two
    concurrent HITL requests can never produce duplicate pending questions.
    """
    from django.db import IntegrityError

    last_exc: Exception | None = None
    for _ in range(max_retries):
        alphabet = string.ascii_uppercase + string.digits
        token = f"Q-{''.join(secrets.choice(alphabet) for _ in range(6))}"
        try:
            return request_user_answer(
                application_id=application_id,
                question_token=token,
                question_text=question_text,
                answer_type=answer_type,
                options=options,
                application_question_field_id=application_question_field_id,
            )
        except IntegrityError as exc:
            last_exc = exc
            continue
    raise last_exc  # type: ignore[misc]


def handle_user_answer(
    pending_question: PendingUserQuestion,
    raw_answer: str,
) -> Application:
    """Process a user answer for a pending question.

    Transaction ordering:
        1. validate/authenticate (performed by Telegram webhook before call)
        2. persist raw + normalized answer (already stored on the question)
        3. mark PendingUserQuestion ANSWERED
        4. update candidate/application-scoped truth (handled at higher level)
        5. mark application READY_TO_RESUME
        6. create resume task / checkpoint (via ResumeCheckpoint)
        7. commit
        8. worker performs resume

    The ``raw_answer`` is the user's exact reply.  The ``normalized_answer``
    is already set on the ``PendingUserQuestion`` by the caller (the webhook
    or poll command) via ``_normalize_stored_answer``.

    Args:
        pending_question: The ``PendingUserQuestion`` that was answered.
        raw_answer: The user's exact answer as received (preserved as source of
            truth).

    Returns:
        The updated ``Application`` instance, now in ``ready_to_resume`` state.
    """
    normalized_answer = pending_question.normalized_answer or ""

    with transaction.atomic():
        # 3. Mark pending question as answered
        pending_question.raw_user_answer = raw_answer
        pending_question.normalized_answer = normalized_answer
        pending_question.answered_at = timezone.now()
        pending_question.status = PendingUserQuestion.Status.ANSWERED
        pending_question.save(
            update_fields=[
                "raw_user_answer",
                "normalized_answer",
                "answered_at",
                "status",
            ],
        )

        # 5. Mark application ready to resume
        application = Application.objects.get(
            id=pending_question.application_id,
        )
        application.status = "ready_to_resume"
        application.save(update_fields=["status", "updated_at"])

        # 4. Update candidate truth only when the answer is a stable candidate fact.
        #    This is intentionally left to the caller / higher-level logic.
        #    Do NOT automatically promote application-specific answers into
        #    permanent candidate truth (Ollama may normalize/interpret, but the
        #    user's actual response remains the source).

    return application