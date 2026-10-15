"""Persistence correctness: dry-run purity, transactions, metric invariants."""

from __future__ import annotations

import pytest

from apps.discovery.ats import worker as ats_worker
from apps.discovery.ats.base import ATSProviderRegistry
from apps.discovery.models import DiscoveredJob, DiscoveryRun
from apps.discovery.sources.engine import DiscoveryEngine, validate_report
from apps.discovery.sources.registry import create_source
from apps.discovery.sources.search import SearchRequest

from test_discovery_engine import _StubProvider, _add, _engine_with, _job


@pytest.mark.django_db
def test_dry_run_creates_no_database_rows():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]))
    assert DiscoveryRun.objects.count() == 0
    run, report = engine.execute(SearchRequest(query="software"), dry_run=True)
    assert DiscoveryRun.objects.count() == 0
    assert DiscoveredJob.objects.count() == 0
    assert report["dry_run"] is True
    assert run.run_id == report["run_id"]
    by_name = {o["source"]: o for o in report["sources"]}
    assert by_name["Board"]["jobs_persisted"] == 0
    assert by_name["Board"]["jobs_would_persist"] == 1
    assert by_name["Board"]["jobs_matched"] == 1
    validate_report(run, report)


@pytest.mark.django_db
def test_validate_report_write_run_invariants():
    # Both sources return the same stub jobs: source-level dedup must
    # collapse them (2 inserted + 2 duplicates, not 4 rows).
    stub = _StubProvider(jobs=[_job(ext="1"), _job(ext="2")])
    _add("One", "one")
    _add("Two", "two")
    engine = _engine_with(stub, threshold=10)
    run, report = engine.execute(SearchRequest(query="software"))
    assert report["dry_run"] is False
    validate_report(run, report)
    assert run.candidates == 4
    assert run.unique_jobs == 2
    assert run.duplicates == 2
    assert DiscoveredJob.objects.count() == 2
    # Second identical run: all duplicates, no new rows.
    run2, report2 = engine.execute(SearchRequest(query="software"))
    validate_report(run2, report2)
    assert run2.unique_jobs == 0
    assert run2.duplicates == 4
    assert DiscoveredJob.objects.count() == 2


@pytest.mark.django_db
def test_validate_report_rejects_inconsistent_metrics():
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=[_job(ext="1")]))
    run, report = engine.execute(SearchRequest())
    report["sources"][0]["jobs_persisted"] = 99
    with pytest.raises(AssertionError):
        validate_report(run, report)


@pytest.mark.django_db
def test_per_source_transaction_rolls_back_partial_batch():
    good = _StubProvider(jobs=[_job(ext="good")])
    flaky = _StubProvider(jobs=[_job(ext="a"), _job(ext="b")])
    registry = ATSProviderRegistry()
    registry.register("stub", lambda: good)
    registry.register("flaky", lambda: flaky)
    create_source(name="Flaky", source_type="ats_company", provider="flaky",
                  identifier="x", discovery_method="public_json", priority=1)
    create_source(name="Good", source_type="ats_company", provider="stub",
                  identifier="y", discovery_method="public_json", priority=2)

    real_upsert = ats_worker.upsert_job
    calls = {"n": 0}

    def _boom(normalized, company, *, run_id=""):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("simulated persist crash")
        return real_upsert(normalized, company, run_id=run_id)

    import apps.discovery.sources.engine as engine_module

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(engine_module, "upsert_job", _boom)
    try:
        engine = DiscoveryEngine(registry=registry, threshold=10 ** 9)
        run, report = engine.execute(SearchRequest())
    finally:
        monkeypatch.undo()

    by_name = {o["source"]: o for o in report["sources"]}
    assert by_name["Flaky"]["status"] == "failed"
    assert "persist" in by_name["Flaky"]["error"]
    assert by_name["Good"]["status"] == "ok"
    # Flaky source rolled back: none of its jobs persisted.
    assert DiscoveredJob.objects.filter(external_job_id="a").count() == 0
    assert DiscoveredJob.objects.filter(external_job_id="b").count() == 0
    assert DiscoveredJob.objects.filter(external_job_id="good").count() == 1
    assert run.failures == 1
    validate_report(run, report)
