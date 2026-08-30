"""URLs for the question bank JSON API (mounted at /api/questions/)."""

from __future__ import annotations

from django.urls import path

from apps.core.api import dispatch_methods

from .api import (
    create_question,
    delete_question,
    list_questions,
    questions_meta,
    update_question,
)
from .hitl import (
    answer_pending_question,
    dismiss_pending_question,
    pending_questions,
    questions_index_status,
)

urlpatterns = [
    # NOTE: no app_name — this urlconf is mounted twice (with and
    # without a trailing slash) for legacy FastAPI parity, and duplicate
    # namespaces would trip urls.W005. The dashboard UI calls the API by
    # literal path, so nothing needs to reverse() here.
    path("meta", questions_meta),
    # HITL endpoints (specific paths must precede the int-pk route)
    path("pending", pending_questions),
    path("answer", answer_pending_question),
    path("pending/<str:key>", dismiss_pending_question),
    path("index/status", questions_index_status),
    path("", dispatch_methods({"GET": list_questions, "POST": create_question})),
    path(
        "<int:qid>",
        dispatch_methods({"PUT": update_question, "DELETE": delete_question}),
    ),
]
