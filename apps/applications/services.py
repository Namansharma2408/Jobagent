"""Service layer for application lifecycle and human-in-the-loop workflow.

Provides shared functions for both the application runner and the Telegram
webhook so that pending question creation, answer handling, and application
state management are consistent across both code paths.

The JobAgent itself is synchronous, but some Django execution environments
may have an asyncio event loop active on the main thread. Django protects
synchronous ORM access from running directly in that context.

To keep the existing synchronous API intact, ORM/database work is moved to a
dedicated worker thread whenever an event loop is active in the calling thread.
"""

from __future__ import annotations

import asyncio
import json
import secrets
import string
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable, TypeVar

from django.db import IntegrityError, close_old_connections, transaction
from django.utils import timezone

from apps.applications.models import Application
from apps.notifications.models import PendingUserQuestion



T = TypeVar("T")


@dataclass
class ResumeCheckpoint:
    """Safe checkpoint for resuming application execution after HITL.

    Never serialize live Playwright objects.
    """

    application_id: int
    question_token: str | None = None
    form_snapshot: dict | None = None
    answer: str | None = None
    answered_at: timezone.datetime | None = None
    status: str | None = None


# ============================================================
# DATABASE EXECUTION HELPERS
# ============================================================


def _run_db_operation(func: Callable[[], T]) -> T:
    """Run a synchronous Django ORM operation safely.

    Normally the operation runs directly in the current thread.

    When an asyncio event loop is active in the current thread, the operation
    is moved to a dedicated worker thread so Django's async-safety protection
    does not raise SynchronousOnlyOperation.

    The public service API remains fully synchronous.
    """

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop is None or not loop.is_running():
        # Phase 2 item 15: Django may still raise
        # SynchronousOnlyOperation when called inside an asgiref async
        # context without a running loop in this thread. Try direct
        # first, fall back to a worker thread on that exact error.
        try:
            return func()
        except Exception as exc:
            from django.core.exceptions import SynchronousOnlyOperation

            if not isinstance(exc, SynchronousOnlyOperation):
                raise
            print(
                "[services] CODE=DB_ASYNC_CONTEXT "
                "SynchronousOnlyOperation without running loop; "
                "retrying in worker thread."
            )

    print(
        "[services] Active asyncio event loop detected; "
        "running Django ORM operation in worker thread."
    )

    def _worker() -> T:
        close_old_connections()
        try:
            return func()
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="django-db") as pool:
        future = pool.submit(_worker)
        return future.result()


# ============================================================
# INTERNAL DATABASE IMPLEMENTATIONS
# ============================================================


def _mark_application_ready_to_resume_db(application_id: int) -> None:
    """Database implementation for mark_application_ready_to_resume()."""

    try:
        application = Application.objects.get(id=application_id)
        application.status = "ready_to_resume"
        application.save(update_fields=["status", "updated_at"])
    except Application.DoesNotExist:
        pass


def _mark_application_waiting_for_user_db(application_id: int) -> None:
    """Database implementation for mark_application_waiting_for_user()."""

    try:
        application = Application.objects.get(id=application_id)
        application.status = "waiting_for_user"
        application.save(update_fields=["status", "updated_at"])
    except Application.DoesNotExist:
        pass


def _request_user_answer_db(
    application_id: int,
    question_token: str,
    question_text: str,
    answer_type: str,
    options: list | None = None,
    application_question_field_id: str | None = None,
) -> PendingUserQuestion:
    """Database implementation for request_user_answer()."""

    import logging
    import re

    _log = logging.getLogger(__name__)

    # Phase 2 item 14: NEVER pass a scanner hash (20-hex form field_id)
    # as the `application_question_id` FK (int PK). A hash string here
    # raised `ValueError: Field 'id' expected a number` 84x in logs.
    # Resolve hash -> real PK via (application_id, field_id), else None.
    resolved_question_pk: int | None = None
    if application_question_field_id is not None:
        raw = str(application_question_field_id).strip()
        if re.fullmatch(r"[0-9]+", raw):
            resolved_question_pk = int(raw)
        elif raw:
            _log.warning(
                "DB_ID_TYPE_MISMATCH CODE=DB_ID_TYPE_MISMATCH "
                f"got form field hash {raw!r}; resolving via "
                "(application_id, field_id) lookup instead of FK assignment"
            )
            try:
                from apps.applications.models import ApplicationQuestion

                row = (
                    ApplicationQuestion.objects.filter(
                        application_id=application_id, field_id=raw
                    )
                    .order_by("-id")
                    .first()
                )
                resolved_question_pk = row.id if row is not None else None
            except Exception as exc:
                _log.warning(
                    "DB_ID_TYPE_MISMATCH CODE=DB_ID_TYPE_MISMATCH "
                    f"lookup failed: {type(exc).__name__}: {exc}; storing NULL FK"
                )
                resolved_question_pk = None

    with transaction.atomic():
        pending_question = PendingUserQuestion.objects.create(
            application_id=application_id,
            question_token=question_token,
            question=question_text,
            answer_type=answer_type,
            options_json=json.dumps(options) if options else None,
            status=PendingUserQuestion.Status.PENDING,
            channel="telegram",
            application_question_id=resolved_question_pk,
        )

        # IMPORTANT:
        # Call the private DB function here rather than the public wrapper.
        # This keeps both operations inside the SAME transaction and SAME
        # database connection/thread.
        _mark_application_waiting_for_user_db(application_id)

    return pending_question


def _handle_user_answer_db(
    pending_question: PendingUserQuestion,
    raw_answer: str,
) -> Application:
    """Database implementation for handle_user_answer()."""

    # Phase 2: normalize the NEW answer, not the stale stored value.
    # The old code read normalized_answer before the atomic block and
    # wrote the stale empty string back, losing the user's reply.
    raw_text = (raw_answer or "").strip()
    try:
        answer_type = str(getattr(pending_question, "answer_type", "text") or "text").lower()
    except Exception:
        answer_type = "text"
    if answer_type == "boolean":
        lowered = raw_text.lower()
        if lowered in {"yes", "y", "true", "1", "agree"}:
            normalized_answer = "yes"
        elif lowered in {"no", "n", "false", "0", "disagree"}:
            normalized_answer = "no"
        else:
            normalized_answer = raw_text
    else:
        normalized_answer = " ".join(raw_text.split())

    with transaction.atomic():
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

        application = Application.objects.get(
            id=pending_question.application_id,
        )

        application.status = "ready_to_resume"

        application.save(
            update_fields=[
                "status",
                "updated_at",
            ],
        )

    # Outside the transaction: learning never blocks or rolls back the answer.
    from apps.forms.answer_learning import learn_from_pending_question

    learn_from_pending_question(pending_question)

    return application


# ============================================================
# SYNCHRONOUS DJANGO SERVICES
# ============================================================


def mark_application_ready_to_resume(application_id: int) -> None:
    """Mark an application as READY_TO_RESUME."""

    _run_db_operation(
        lambda: _mark_application_ready_to_resume_db(application_id)
    )


def mark_application_waiting_for_user(application_id: int) -> None:
    """Mark an application as WAITING_FOR_USER."""

    _run_db_operation(
        lambda: _mark_application_waiting_for_user_db(application_id)
    )


def request_user_answer(
    application_id: int,
    question_token: str,
    question_text: str,
    answer_type: str,
    options: list | None = None,
    application_question_field_id: str | None = None,
) -> PendingUserQuestion:
    """Create a pending HITL question.

    This function intentionally remains synchronous because the existing
    application agent calls it synchronously.

    When called while an asyncio event loop is active, the Django ORM work
    automatically runs in a dedicated worker thread.
    """

    # Diagnostic logging retained so we can verify the environment.
    try:
        loop = asyncio.get_running_loop()

        print("[DEBUG] ========================================")
        print("[DEBUG] ACTIVE EVENT LOOP:", loop)
        print("[DEBUG] LOOP CLASS:", type(loop))
        print("[DEBUG] THREAD:", threading.current_thread().name)
        print("[DEBUG] THREAD ID:", threading.get_ident())

        try:
            task = asyncio.current_task()
            print("[DEBUG] CURRENT TASK:", task)

            if task is not None:
                print("[DEBUG] TASK COROUTINE:", task.get_coro())
                print("[DEBUG] TASK NAME:", task.get_name())

                print("[DEBUG] TASK STACK:")
                for frame in task.get_stack():
                    print(
                        f"  {frame.f_code.co_filename}:"
                        f"{frame.f_lineno} in {frame.f_code.co_name}"
                    )
        except Exception as exc:
            print("[DEBUG] TASK INSPECTION ERROR:", exc)

    except RuntimeError:
        print("[DEBUG] NO ACTIVE EVENT LOOP")

    return _run_db_operation(
        lambda: _request_user_answer_db(
            application_id=application_id,
            question_token=question_token,
            question_text=question_text,
            answer_type=answer_type,
            options=options,
            application_question_field_id=application_question_field_id,
        )
    )


def request_user_answer_auto_token(
    application_id: int,
    question_text: str,
    answer_type: str,
    options: list | None = None,
    application_question_field_id: str | None = None,
    *,
    max_retries: int = 5,
) -> PendingUserQuestion:
    """Create a pending question with a collision-safe token."""

    last_exc: Exception | None = None

    alphabet = string.ascii_uppercase + string.digits

    for _ in range(max_retries):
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

    if last_exc is not None:
        raise last_exc

    raise RuntimeError(
        "Failed to create pending user question after retries."
    )


def handle_user_answer(
    pending_question: PendingUserQuestion,
    raw_answer: str,
) -> Application:
    """Persist an answer and mark the application READY_TO_RESUME.

    This remains a synchronous public API.

    When called while an asyncio event loop is active, all Django ORM work is
    executed in a dedicated worker thread.
    """

    return _run_db_operation(
        lambda: _handle_user_answer_db(
            pending_question=pending_question,
            raw_answer=raw_answer,
        )
    )