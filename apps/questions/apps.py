"""AppConfig for the question bank.

``ready()`` re-establishes the FTS5 index that the FastAPI dashboard used
to bootstrap in its lifespan hook. It is skipped under pytest so tests
control index lifecycle explicitly.
"""

from __future__ import annotations

import os

from django.apps import AppConfig


class QuestionsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.questions"
    verbose_name = "Question Bank"

    def ready(self) -> None:
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return
        try:
            from apps.knowledge.db import ensure_fts

            from apps.knowledge.db.engine import engine
        except Exception:  # pragma: no cover - defensive
            return
        try:
            ensure_fts(engine)
        except Exception:
            # Never block startup on index maintenance.
            pass
