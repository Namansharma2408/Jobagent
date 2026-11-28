
import hashlib
import os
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


@pytest.fixture(autouse=True)
def _disable_indeed_authorization_in_tests(monkeypatch):
    """Keep live Indeed browser access and submission disabled by default.

    Tests that specifically exercise authorized behavior may explicitly
    override these variables with monkeypatch.setenv().
    """
    monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_BROWSER", "0")
    monkeypatch.setenv("JOBAGENT_INDEED_AUTHORIZED_APPLY", "0")
    # The AI key picker is on (Mistral) in config; tests never call a live model.
    monkeypatch.setenv("JOBAGENT_LLM_KEY_PICKER", "0")


@pytest.fixture(autouse=True)
def _isolated_approval_ledger(tmp_path_factory, monkeypatch, request):
    """Keep every test away from the operator's real approval ledger.

    ``data/review_approvals.jsonl`` is a safety artifact: an approval in it
    authorises a real submission. A test that writes there can therefore
    authorise a submission the operator never approved.

    Two guards, both active for every test:

    1. The module default ledger is rebound to a temporary file.
    2. The operator's real ledger is hashed before and after the test.
    """
    from apps.applications import readiness

    real_ledger = Path(readiness.APPROVAL_LEDGER)
    before = _ledger_digest(real_ledger)

    sandbox = tmp_path_factory.mktemp("approval-ledger") / "approvals.jsonl"
    monkeypatch.setattr(readiness, "APPROVAL_LEDGER", sandbox)

    yield sandbox

    after = _ledger_digest(real_ledger)
    assert after == before, (
        "a test modified the operator's real approval ledger "
        f"({real_ledger}); the test suite must never touch it"
    )


def _ledger_digest(path: Path) -> str:
    """Content digest of a ledger file (empty string when absent)."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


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
    """Disable the production remote-only filter for fake test jobs.

    Fake jobs across the suite often have no remote signals. The production
    remote-only gate would reject those jobs, making unrelated tests fail.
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


# ---------------------------------------------------------------------------
# Test-cost profiles (see docs/testing.md).
#
# Pytest markers are assigned centrally by filename, rather than editing
# each test file. Unmarked tests remain in the fast profile by default.
# ---------------------------------------------------------------------------

_SOAK_FILES = {
    "test_soak.py",
}

_E2E_FILES = {
    "test_browser_manager.py",
    "test_application_dry_run.py",
    "test_application_exploration.py",
    "test_application_hardening.py",
    "test_application_matrix.py",
    "test_application_worker.py",
    "test_form_engine_fixes.py",
    "test_failure_injection.py",
    "test_upload_validation.py",
    "test_people_connect_safety.py",
    "test_people_connect_more_menu.py",
    "test_people_connect_invite_url.py",
    "test_people_connection_diagnostics.py",
    "test_people_queue_processing.py",
    "test_people_queue_gate.py",
    "test_wellfound_live_dryrun.py",
    "test_wellfound_live_apply_resilience.py",
    "test_people_cli.py",
}

_INTEGRATION_FILES = {
    "test_discovery_engine.py",
    "test_discovery_persistence.py",
    "test_discovery_concurrency.py",
    "test_discovery_dedup.py",
    "test_discovery_pipeline.py",
    "test_discovery_queue.py",
    "test_discovery_state.py",
    "test_discovery_identity.py",
    "test_ats_worker.py",
    "test_health_transitions.py",
    "test_pacing.py",
    "test_pacing_integration.py",
    "test_state_machine.py",
    "test_database_graph.py",
    "test_graph_migration.py",
    "test_integration_flow.py",
    "test_indeed_discovery_persistence.py",
    "test_jobagent_throughput.py",
    "test_scanner_bulk.py",
    "test_needs_review_harvest.py",
    "test_form_readiness.py",
    "test_django_models.py",
    "test_observability.py",
    "test_opencode_provider.py",
    "test_openrouter_provider.py",
    "test_local_model_hybrid.py",
    "test_external_applications.py",
    "test_job_queue.py",
    "test_question_ontology_compiler.py",
    "test_leadgen_cli.py",
    "test_leadgen_dedup.py",
    "test_leadgen_discovery.py",
    "test_leadgen_exports.py",
    "test_leadgen_outreach.py",
    "test_leadgen_pipeline.py",
    "test_leadgen_scoring.py",
    "test_leadgen_acquisition.py",
    "test_leadgen_metrics.py",
}

_CONTRACT_FILES = {
    "test_ats_ashby.py",
    "test_ats_greenhouse.py",
    "test_ats_lever.py",
    "test_ats_indeed.py",
    "test_ats_registry.py",
    "test_board_adapters.py",
    "test_boards_registry.py",
    "test_source_registry.py",
    "test_indeed_integration.py",
    "test_leadgen_sources.py",
    "test_leadgen_operator_store.py",
    "test_leadgen_web_discovery.py",
    "test_leadgen_public_sources.py",
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        name = os.path.basename(str(getattr(item, "fspath", "")))
        markers = []

        if name in _SOAK_FILES:
            markers.append("soak")
        if name in _E2E_FILES:
            markers.append("e2e")
        if name in _INTEGRATION_FILES:
            markers.append("integration")
        if name in _CONTRACT_FILES:
            markers.append("contract")

        for marker in markers:
            item.add_marker(marker)
