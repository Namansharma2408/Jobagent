"""Discovery-engine tests: search, multi-source, isolation, health, caps."""

from __future__ import annotations

import pytest

from apps.discovery.ats.base import ATSProvider, ATSProviderRegistry
from apps.discovery.ats.types import ATSTransientError
from apps.discovery.models import DiscoveredJob, JobSource
from apps.discovery.providers.base import NormalizedJob
from apps.discovery.sources.capabilities import provider_capabilities, supports
from apps.discovery.sources.engine import DiscoveryEngine
from apps.discovery.sources.registry import create_source
from apps.discovery.sources.search import SearchRequest, matches_search
from apps.pacing.state_machine import ApplicationState


@pytest.fixture(autouse=True)
def _isolate_pacing(monkeypatch):
    monkeypatch.setattr(ATSProvider, "_wait_for_slot", lambda self: None)
    from apps.pacing.circuit_breaker import get_circuit_breaker

    for _name in ("greenhouse", "lever", "ashby", "stub"):
        try:
            get_circuit_breaker(_name).reset()
        except Exception:
            pass
    yield
    for _name in ("greenhouse", "lever", "ashby", "stub"):
        try:
            get_circuit_breaker(_name).reset()
        except Exception:
            pass


def _job(provider="stub", ext="1", **over):
    base = dict(
        provider=provider,
        canonical_url=f"https://jobs.example.com/{provider}/{ext}",
        title="Software Engineer",
        company="Acme",
        external_job_id=ext,
        description="Build distributed systems in Python. " * 10,
        location="Berlin, Germany",
        remote=True,
        employment_type="Full-time",
        department="Engineering",
        parser_version="test",
    )
    base.update(over)
    return NormalizedJob(**base)


class _StubProvider(ATSProvider):
    name = "stub"
    capabilities = frozenset({"location_filter", "remote_filter", "application_url"})

    def __init__(self, jobs=None, error=None):
        super().__init__(session=None, sleep=lambda s: None)
        self._jobs = list(jobs or [])
        self._error = error
        self._session = None
        self.calls: list[tuple[str, str]] = []

    def discover_jobs(self, company, identifier):
        self.calls.append((company, identifier))
        if self._error is not None:
            raise self._error
        return list(self._jobs)

    def normalize_posting(self, posting, *, company, identifier):
        return None


def _engine_with(stub, **kwargs):
    registry = ATSProviderRegistry()
    registry.register("stub", lambda: stub)
    return DiscoveryEngine(registry=registry, **kwargs)


def _add(name, identifier, **over):
    params = dict(
        name=name,
        source_type="ats_company",
        provider="stub",
        identifier=identifier,
        discovery_method="public_json",
    )
    params.update(over)
    return create_source(**params)


@pytest.mark.django_db
def test_multi_source_search_persists_and_scores():
    stub = _StubProvider(jobs=[_job(ext="1"), _job(ext="2")])
    _add("One", "one")
    _add("Two", "two")
    engine = _engine_with(stub, threshold=10)
    run, report = engine.execute(SearchRequest(query="software"))
    assert run.unique_jobs == 2
    assert run.failures == 0
    assert {o["source"] for o in report["sources"]} == {"One", "Two"}
    assert stub.calls == [("One", "one"), ("Two", "two")]
    assert DiscoveredJob.objects.count() == 2


@pytest.mark.django_db
def test_no_matching_sources_runs_empty_but_completes():
    engine = _engine_with(_StubProvider())
    run, report = engine.execute(SearchRequest(query="engineer"))
    assert run.status == "COMPLETED"
    assert report["sources"] == []
    assert run.unique_jobs == 0


@pytest.mark.django_db
def test_search_filters_remote_and_keyword_post_hoc():
    jobs = [
        _job(ext="1", title="Software Engineer", remote=True),
        _job(ext="2", title="Office Manager", location="Berlin", remote=False),
        _job(ext="3", title="Software Engineer", location="Paris", remote=False),
    ]
    _add("Board", "board")
    engine = _engine_with(_StubProvider(jobs=jobs), threshold=10**9)
    run, _ = engine.execute(SearchRequest(query="software", remote=True))
    assert run.unique_jobs == 1
    job = DiscoveredJob.objects.get()
    assert job.external_job_id == "1"


@pytest.mark.django_db
def test_missing_fields_never_exclude():
    job = _job(ext="1", employment_type=None, department=None)
    assert matches_search(job, SearchRequest(employment_types=["Full-time"],
                                             departments=["Engineering"]))
    assert not matches_search(
        _job(ext="2", employment_type="Part-time"),
        SearchRequest(employment_types=["Full-time"]),
    )


@pytest.mark.django_db
def test_max_results_caps_persisted_writes():
    stub = _StubProvider(jobs=[_job(ext=str(i)) for i in range(5)])
    _add("Board", "board")
    engine = _engine_with(stub, threshold=10**9)
    run, _ = engine.execute(SearchRequest(max_results=2))
    assert run.unique_jobs == 2
    assert DiscoveredJob.objects.count() == 2


@pytest.mark.django_db
def test_failing_source_does_not_stop_others_and_marks_health():
    good = _StubProvider(jobs=[_job(ext="1")])
    registry = ATSProviderRegistry()
    registry.register("stub", lambda: good)
    # Route the failing source through its own provider name.
    failing_provider = _StubProvider(error=ATSTransientError("bad", "boom"))
    failing_provider.name = "bad"
    registry.register("bad", lambda: failing_provider)
    _add("Bad", "bad", provider="bad", priority=1)
    _add("Good", "good", priority=2)
    engine = DiscoveryEngine(registry=registry, threshold=10**9)
    run, report = engine.execute(SearchRequest())
    assert run.unique_jobs == 1
    assert run.failures == 1
    by_name = {o["source"]: o for o in report["sources"]}
    assert by_name["Bad"]["status"] == "failed"
    assert by_name["Good"]["status"] == "ok"
    bad_row = JobSource.objects.get(name="Bad")
    good_row = JobSource.objects.get(name="Good")
    assert bad_row.health_status == "degraded"
    assert bad_row.consecutive_failures == 1
    assert bad_row.last_failure_at is not None
    assert good_row.health_status == "healthy"
    assert good_row.last_success_at is not None


@pytest.mark.django_db
def test_repeated_failures_escalate_to_failing():
    stub = _StubProvider(error=ATSTransientError("stub", "down"))
    _add("Flaky", "flaky")
    engine = _engine_with(stub)
    for _ in range(3):
        engine.execute(SearchRequest())
    row = JobSource.objects.get(name="Flaky")
    assert row.health_status == "failing"
    assert row.consecutive_failures == 3


@pytest.mark.django_db
def test_dry_run_writes_nothing_and_preserves_health():
    stub = _StubProvider(jobs=[_job(ext="1")])
    _add("Board", "board")
    engine = _engine_with(stub)
    run, _ = engine.execute(SearchRequest(), dry_run=True)
    assert run.unique_jobs == 0
    assert DiscoveredJob.objects.count() == 0
    row = JobSource.objects.get(name="Board")
    assert row.last_success_at is None
    assert row.health_status == "healthy"


@pytest.mark.django_db
def test_engine_never_regresses_applied_jobs():
    stub = _StubProvider(jobs=[_job(ext="1")])
    _add("Board", "board")
    engine = _engine_with(stub, threshold=10**9)
    engine.execute(SearchRequest())
    job = DiscoveredJob.objects.get()
    job.status = ApplicationState.SUBMITTED.value
    job.score = 42.0
    job.save()
    engine.execute(SearchRequest())
    job.refresh_from_db()
    assert job.status == ApplicationState.SUBMITTED.value
    assert job.score == 42.0
    assert DiscoveredJob.objects.count() == 1


@pytest.mark.django_db
def test_builtin_provider_capabilities_advertised():
    import apps.discovery.ats.ashby  # noqa: F401
    import apps.discovery.ats.greenhouse  # noqa: F401
    import apps.discovery.ats.lever  # noqa: F401
    from apps.discovery.ats.base import get_ats_registry

    registry = get_ats_registry()
    assert "application_url" in provider_capabilities("greenhouse")
    assert "compensation" in provider_capabilities("lever")
    assert "published_at" in provider_capabilities("ashby")
    assert supports("lever", "remote_filter")
    assert not supports("greenhouse", "compensation")
    assert provider_capabilities("nope") == frozenset()
    assert set(registry.names) >= {"greenhouse", "lever", "ashby"}
