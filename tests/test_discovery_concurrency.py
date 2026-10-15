"""Bounded concurrent fetch, error classification, notification sinks."""

from __future__ import annotations

import threading
import time

import pytest

from apps.discovery.ats.base import ATSProviderRegistry
from apps.discovery.ats.types import (
    ATSConfigurationError,
    ATSRateLimited,
    ATSTransientError,
)
from apps.discovery.models import DiscoveredJob, JobSource
from apps.discovery.sources.engine import (
    DiscoveryEngine,
    _classify_fetch_error,
    validate_report,
)
from apps.discovery.sources.registry import create_source
from apps.discovery.sources.search import SearchRequest
from apps.pacing.errors import ErrorClass

from test_discovery_engine import _StubProvider, _job


class _TimedStub(_StubProvider):
    """Tracks max in-flight discover_jobs calls."""

    def __init__(self, jobs=None, error=None, delay=0.05):
        super().__init__(jobs=jobs, error=error)
        self.delay = delay
        self._lock = threading.Lock()
        self.in_flight = 0
        self.max_seen = 0

    def discover_jobs(self, company, identifier):
        with self._lock:
            self.in_flight += 1
            self.max_seen = max(self.max_seen, self.in_flight)
        try:
            time.sleep(self.delay)
            jobs = super().discover_jobs(company, identifier)
            # Route to the requesting board so each source sees its own jobs.
            routed = [j for j in jobs if j.external_job_id.startswith(identifier)]
            return routed or jobs
        finally:
            with self._lock:
                self.in_flight -= 1


def _concurrent_setup(jobs_per_source=2, providers=("stub",), **over):
    registry = ATSProviderRegistry()
    stubs = {}
    for name in providers:
        stub = _TimedStub(jobs=[])
        registry.register(name, lambda s=stub: s)
        stubs[name] = stub
    for idx, name in enumerate(providers):
        for k in range(over.get("sources_per_provider", 1)):
            sid = f"{name}-{k}"
            stubs[name]._jobs.extend(
                _job(provider=name, ext=f"{sid}-{i}",
                     canonical_url=f"https://jobs.example.com/{sid}/{i}")
                for i in range(jobs_per_source)
            )
            create_source(
                name=sid, source_type="ats_company",
                provider=name, identifier=sid,
                discovery_method="public_json", priority=idx * 10 + k,
            )
    return registry, stubs


@pytest.mark.django_db
def test_concurrent_fetch_persists_all_and_validates():
    registry, _ = _concurrent_setup(
        jobs_per_source=2, providers=("aaa", "bbb"),
        sources_per_provider=2,
    )
    engine = DiscoveryEngine(registry=registry, threshold=10)
    run, report = engine.execute(SearchRequest(query="software"),
                                 max_workers=4)
    validate_report(run, report)
    assert run.candidates == 8
    assert run.unique_jobs == 8
    assert {o["source"] for o in report["sources"]} == {
        "aaa-0", "aaa-1", "bbb-0", "bbb-1"
    }
    assert all(o["status"] == "ok" for o in report["sources"])


@pytest.mark.django_db
def test_provider_budget_bounds_same_provider_concurrency():
    registry = ATSProviderRegistry()
    stub = _TimedStub(jobs=[_job(ext="x")], delay=0.05)
    registry.register("stub", lambda: stub)
    for k in range(4):
        create_source(
            name=f"S{k}", source_type="ats_company", provider="stub",
            identifier=f"s{k}", discovery_method="public_json", priority=k,
            concurrency_limit=1,
        )
    engine = DiscoveryEngine(registry=registry, threshold=10)
    engine.execute(SearchRequest(query="software"), max_workers=8)
    assert stub.max_seen == 1


@pytest.mark.django_db
def test_concurrent_isolation_failing_source_does_not_block():
    registry = ATSProviderRegistry()
    good = _TimedStub(jobs=[_job(provider="good", ext="1",
                                 canonical_url="https://jobs.example.com/g/1")])
    bad = _TimedStub(error=ATSTransientError("bad", "boom"))
    bad.name = "bad"
    registry.register("good", lambda: good)
    registry.register("bad", lambda: bad)
    create_source(name="Bad", source_type="ats_company", provider="bad",
                  identifier="b", discovery_method="public_json", priority=1)
    create_source(name="Good", source_type="ats_company", provider="good",
                  identifier="g", discovery_method="public_json", priority=2)
    engine = DiscoveryEngine(registry=registry, threshold=10)
    run, report = engine.execute(SearchRequest(), max_workers=4)
    validate_report(run, report)
    assert DiscoveredJob.objects.count() == 1
    assert run.failures == 1
    by_name = {o["source"]: o for o in report["sources"]}
    assert by_name["Bad"]["error_class"] == ErrorClass.TRANSIENT_NETWORK.value


@pytest.mark.django_db
def test_classify_fetch_error_matrix():
    assert _classify_fetch_error(
        ATSConfigurationError("greenhouse", "bad token")
    ) == ErrorClass.PROVIDER_RESTRICTION
    assert _classify_fetch_error(
        ATSRateLimited("lever", "429")
    ) == ErrorClass.RATE_LIMIT
    assert _classify_fetch_error(
        ATSTransientError("ashby", "timeout")
    ) == ErrorClass.TRANSIENT_NETWORK
    assert _classify_fetch_error(
        RuntimeError("weird new failure")
    ) == ErrorClass.UNKNOWN


@pytest.mark.django_db
def test_fatal_errors_escalate_immediately_transient_gradually():
    from test_discovery_engine import _add

    registry = ATSProviderRegistry()
    registry.register("stub", lambda: _StubProvider(
        error=ATSConfigurationError("stub", "bad board")))
    _add("Board", "board")
    engine = DiscoveryEngine(registry=registry)
    _, report = engine.execute(SearchRequest())
    assert report["sources"][0]["error_class"] == (
        ErrorClass.PROVIDER_RESTRICTION.value
    )
    row = JobSource.objects.get(name="Board")
    assert row.health_status == "failing"
    assert row.consecutive_failures == 3


class _RecordingSink:
    def __init__(self, fail=False):
        self.events = []
        self.fail = fail

    def send(self, event):
        if self.fail:
            raise RuntimeError("sink down")
        self.events.append(event)


@pytest.mark.django_db
def test_failing_source_notifies_sink_and_sink_failure_is_safe():
    from test_discovery_engine import _add

    registry = ATSProviderRegistry()
    registry.register("stub", lambda: _StubProvider(
        error=ATSTransientError("stub", "down")))
    _add("Board", "board")
    sink = _RecordingSink()
    engine = DiscoveryEngine(registry=registry, sink=sink)
    for _ in range(3):
        engine.execute(SearchRequest())
    kinds = [e.kind for e in sink.events]
    assert kinds == ["source_failing"]
    assert sink.events[0].metadata["provider"] == "stub"

    broken = _RecordingSink(fail=True)
    engine2 = DiscoveryEngine(registry=registry, sink=broken)
    run, report = engine2.execute(SearchRequest())
    assert run.failures == 1
    validate_report(run, report)
