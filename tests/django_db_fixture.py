"""Test-database helpers for the Django ORM models.

The JobAgent domain models are ``managed = False`` (they mirror the
legacy SQLAlchemy schema in ``data/jobagent.db``), so pytest-django's
migrate-based test database does not create them. The ``django_models``
fixture (defined in ``conftest.py`` so pytest can discover it) uses the
model list below to create the twelve legacy tables directly on the test
database via Django's schema editor and drops them afterwards — the
production database is never touched.
"""

from __future__ import annotations


def get_unmanaged_models():
    """Lazy import of unmanaged models to avoid AppRegistryNotReady errors."""
    from apps.applications.models import (
        Application,
        ApplicationQuestion,
        UserQuestion,
    )
    from apps.graph.models import (
        CandidateEntity,
        CandidateFact,
        CandidateRelationship,
    )
    from apps.observability.models import AuditLog, LLMRun, SystemSetting
    from apps.questions.models import Question, QuestionAlias, QuestionKeyword

    return [
        Question,
        QuestionAlias,
        QuestionKeyword,
        CandidateEntity,
        CandidateFact,
        CandidateRelationship,
        Application,
        ApplicationQuestion,
        UserQuestion,
        LLMRun,
        AuditLog,
        SystemSetting,
    ]


# For backward compatibility with code that iterates ALL_UNMANAGED_MODELS
# at runtime (not at import time), provide a callable that returns the list.
def ALL_UNMANAGED_MODELS():
    return get_unmanaged_models()