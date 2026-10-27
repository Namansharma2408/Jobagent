"""Indeed discovery-provider contract tests: fail closed, zero network.

The provider is a deliberate boundary, not a transport (see
``docs/indeed_integration.md``): Indeed has no authorized job-seeker
search API for this application, so every live call must fail
observably, non-retryably, and without touching the network — and the
discovery engine must surface it as a fatal ``provider_restriction``
without disturbing other sources.
"""

from __future__ import annotations

import pytest

import apps.discovery.ats.indeed  # noqa: F401  (side-effect registration)
from apps.discovery.ats.base import (
    ATSProvider,
    ATSProviderRegistry,
    get_ats_registry,
)
from apps.discovery.ats.indeed import BLOCKED_REASON, PARSER_VERSION, IndeedProvider
from apps.discovery.ats.types import ATSAuthorizationError
from apps.discovery.models import DiscoveredJob, JobSource
from apps.discovery.providers.base import NormalizedJob
from apps.discovery.sources.engine import DiscoveryEngine
from apps.discovery.sources.registry import create_source
from apps.discovery.sources.search import SearchRequest


class _ExplodingSession:
    """Any HTTP attempt is a hard test failure."""

    def __init__(self) -> None:
        self.calls = 0

    def get(self, *args, **kwargs):  # pragma: no cover - must never run
        self.calls += 1
        raise AssertionError("Indeed provider must never touch the network")

    def post(self, *args, **kwargs):  # pragma: no cover - must never run
        self.calls += 1
        raise AssertionError("Indeed provider must never touch the network")


def _provider():
    session = _ExplodingSession()
    provider = IndeedProvider(session=session, sleep=lambda s: None)
    return provider, session


class _StubProvider(ATSProvider):
    name = "stub"

    def __init__(self, jobs=None):
        super().__init__(session=None, sleep=lambda s: None)
        self._jobs = list(jobs or [])
        self._session = None
        self.calls: list[tuple[str, str]] = []

    def discover_jobs(self, company, identifier):
        self.calls.append((company, identifier))
        return list(self._jobs)

    def normalize_posting(self, posting, *, company, identifier):
        return None


def _job(ext="1"):
    return NormalizedJob(
        provider="stub",
        canonical_url=f"https://jobs.example.com/stub/{ext}",
        title="Software Engineer",
        company="Acme",
        external_job_id=ext,
        description="Build distributed systems in Python. " * 10,
        location="Berlin, Germany",
        parser_version="test",
    )


@pytest.fixture(autouse=True)
def _isolate_pacing(monkeypatch):
    monkeypatch.setattr(ATSProvider, "_wait_for_slot", lambda self: None)
    from apps.pacing.circuit_breaker import get_circuit_breaker

    for _name in ("indeed", "stub"):
        try:
            get_circuit_breaker(_name).reset()
        except Exception:
            pass
    yield
    for _name in ("indeed", "stub"):
        try:
            get_circuit_breaker(_name).reset()
        except Exception:
            pass


# ============================================================
# Provider contract
# ============================================================


def test_provider_registered_under_indeed():
    registry = get_ats_registry()
    assert "indeed" in registry.names
    provider = registry.get("indeed")
    assert isinstance(provider, IndeedProvider)
    assert provider.name == "indeed"


def test_provider_advertises_no_capabilities():
    # There is no authorized interface to search/filter/paginate with;
    # claiming any capability would be a fabricated integration.
    assert IndeedProvider.capabilities == frozenset()


def test_discover_jobs_raises_authorization_error_without_network():
    provider, session = _provider()
    with pytest.raises(ATSAuthorizationError) as excinfo:
        provider.discover_jobs("Acme", "acme")
    err = excinfo.value
    assert err.retryable is False
    assert err.provider == "indeed"
    assert "no authorized job-seeker search API" in str(err)
    assert BLOCKED_REASON in str(err)
    assert session.calls == 0


def test_normalize_posting_returns_none_without_network():
    provider, session = _provider()
    result = provider.normalize_posting(
        {"id": 1, "title": "Anything"}, company="Acme", identifier="acme"
    )
    assert result is None
    assert session.calls == 0


def test_blocked_reason_is_actionable_and_documented():
    assert "docs/indeed_integration.md" in BLOCKED_REASON
    assert "written permission" in BLOCKED_REASON
    assert PARSER_VERSION.startswith("ats_indeed_")


# ============================================================
# Engine behavior: fatal classification, isolation, health
# ============================================================


@pytest.mark.django_db
def test_engine_classifies_indeed_as_provider_restriction_and_fails_fast():
    stub = _StubProvider(jobs=[_job("1")])
    registry = ATSProviderRegistry()
    registry.register("indeed", IndeedProvider)
    registry.register("stub", lambda: stub)

    create_source(
        name="Indeed blocked",
        source_type="job_board",
        provider="indeed",
        identifier="",
        discovery_method="public_api",
        priority=1,
    )
    create_source(
        name="Good ATS",
        source_type="ats_company",
        provider="stub",
        identifier="good",
        discovery_method="public_json",
        priority=2,
    )

    engine = DiscoveryEngine(registry=registry, threshold=10**9)
    run, report = engine.execute(SearchRequest())

    # Other sources are unaffected; the blocked source fails one attempt.
    assert run.unique_jobs == 1
    assert run.failures == 1
    assert DiscoveredJob.objects.count() == 1
    by_name = {o["source"]: o for o in report["sources"]}
    assert by_name["Indeed blocked"]["status"] == "failed"
    assert by_name["Indeed blocked"]["error_class"] == "provider_restriction"
    assert by_name["Good ATS"]["status"] == "ok"

    indeed_row = JobSource.objects.get(name="Indeed blocked")
    good_row = JobSource.objects.get(name="Good ATS")
    # Fatal class escalates to FAILING on the very first run (no retry loop).
    assert indeed_row.health_status == JobSource.HealthStatus.FAILING
    assert indeed_row.consecutive_failures >= 3
    assert indeed_row.last_failure_at is not None
    assert good_row.health_status == JobSource.HealthStatus.HEALTHY
    assert good_row.last_success_at is not None
    assert stub.calls == [("Good ATS", "good")]


@pytest.mark.django_db
def test_engine_dry_run_never_persists_or_mutates_health_for_indeed():
    registry = ATSProviderRegistry()
    registry.register("indeed", IndeedProvider)
    create_source(
        name="Indeed blocked",
        source_type="job_board",
        provider="indeed",
        identifier="",
        discovery_method="public_api",
    )
    engine = DiscoveryEngine(registry=registry)
    run, report = engine.execute(SearchRequest(), dry_run=True)
    assert run.failures == 1
    assert DiscoveredJob.objects.count() == 0
    row = JobSource.objects.get(name="Indeed blocked")
    assert row.health_status == JobSource.HealthStatus.HEALTHY
    assert row.consecutive_failures == 0
    assert row.last_failure_at is None
    by_name = {o["source"]: o for o in report["sources"]}
    assert by_name["Indeed blocked"]["error_class"] == "provider_restriction"
