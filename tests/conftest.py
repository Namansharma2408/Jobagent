import sys
from pathlib import Path

import pytest
from django.db import connection

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _ensure_production_legacy_tables() -> None:
    """Idempotently create any legacy tables missing from data/jobagent.db.

    SQLAlchemy only materialized the question-bank tables there so far;
    ``create_all`` is additive (checkfirst=True), so this never rewrites
    an existing table — it just completes the schema the Django ORM port
    expects to find. Runs once per session.
    """

    from apps.knowledge.db import Base
    import apps.knowledge.db.models  # noqa: F401 - register tables on Base
    from apps.knowledge.db.engine import engine

    Base.metadata.create_all(engine)


def pytest_configure(config):
    # Skip when running under pytest-django's DB creation for tests that
    # do not need it; harmless either way because create_all is additive.
    try:
        _ensure_production_legacy_tables()
    except Exception:
        pass


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Create the unmanaged legacy tables on the test DB, once per session.

    DDL must happen outside the per-test atomic block (SQLite's schema
    editor cannot run inside a transaction), so this hooks pytest-django's
    session-scoped setup. Per-test data changes still roll back because
    every test runs inside an atomic savepoint on the same connection.
    """
    from django_db_fixture import ALL_UNMANAGED_MODELS

    models = ALL_UNMANAGED_MODELS()
    with django_db_blocker.unblock():
        with connection.schema_editor() as editor:
            for model in models:
                editor.create_model(model)
    yield
    with django_db_blocker.unblock():
        with connection.schema_editor() as editor:
            # Drop in reverse dependency order.
            for model in reversed(models):
                editor.delete_model(model)


@pytest.fixture()
def django_models():
    """Expose the unmanaged model list to individual tests.
    
    Returns a callable that returns the model list when invoked.
    This avoids importing Django models at fixture setup time.
    """
    def _get_models():
        from django_db_fixture import get_unmanaged_models
        return get_unmanaged_models()
    return _get_models


@pytest.fixture(autouse=True)
def _disable_remote_only_gate(monkeypatch):
    """
    Fake jobs used across the suite carry no real remote signals,
    so the production remote-only gate (config/search_config.json:
    "remote_only": true) would reject every one of them.

    Disable the gate for all tests. `check_job_remote` resolves
    `remote_only_enabled` through apps.jobboards.remote_filter's module globals
    at call time, so patching it there covers glassdoor/indeed/main;
    modules that bound the name at import time (wellfound,
    career_pages) are patched in their own namespaces.
    """

    def _disabled(*args, **kwargs):
        return False

    monkeypatch.setattr(
        "apps.jobboards.remote_filter.remote_only_enabled",
        _disabled,
    )

    import apps.jobboards.boards.wellfound as wellfound_mod

    monkeypatch.setattr(
        wellfound_mod,
        "remote_only_enabled",
        _disabled,
    )

    import apps.jobboards.career_pages as career_pages_mod

    monkeypatch.setattr(
        career_pages_mod,
        "remote_only_enabled",
        _disabled,
    )
