"""ATS worker integration tests (SQLite persistence, dedup, states)."""

from __future__ import annotations

import pytest

from apps.discovery.ats.base import ATSProvider, ATSProviderRegistry
from apps.discovery.ats.types import ATSCompany
from apps.discovery.ats.worker import run_ats_discovery, upsert_job
from apps.discovery.filtering import FilterConfig
from apps.discovery.models import DiscoveredJob
from apps.discovery.providers.base import NormalizedJob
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


def _job(provider="greenhouse", ext="1", **over):
    base = dict(
        provider=provider,
        canonical_url=f"https://jobs.example.com/{provider}/{ext}",
        title="Software Engineer",
        company="Acme",
        external_job_id=ext,
        description="Build APIs. " * 30,
        location="Remote",
        remote=True,
        employment_type="Full-time",
        parser_version="test",
    )
    base.update(over)
    return NormalizedJob(**base)


class _StubProvider(ATSProvider):
    name = "stub"

    def __init__(self, jobs=None, error=None):
        super().__init__(session=None, sleep=lambda s: None)
        self._jobs = list(jobs or [])
        self._error = error
        # Avoid real HTTP sessions entirely.
        self._session = None

    def discover_jobs(self, company, identifier):
        if self._error is not None:
            raise self._error
        return list(self._jobs)

    def normalize_posting(self, posting, *, company, identifier):
        return None


def _registry_with(stub):
    registry = ATSProviderRegistry()
    registry.register("stub", lambda: stub)
    return registry


@pytest.mark.django_db
def test_persist_and_ready_transition():
    stub = _StubProvider(jobs=[_job(ext="1"), _job(ext="2", title="Intern")])
    registry = _registry_with(stub)
    companies = [ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme")]
    run, metrics = run_ats_discovery(
        companies,
        registry=registry,
        filter_config=FilterConfig(excluded_titles=("intern",)),
        threshold=10,
        keywords=("software",),
    )
    assert run.unique_jobs == 2
    assert run.filtered == 1
    assert run.ready == 1
    statuses = set(DiscoveredJob.objects.values_list("status", flat=True))
    assert ApplicationState.QUEUED.value in statuses
    assert ApplicationState.FILTERED.value in statuses
    assert metrics["stub"].jobs_inserted == 2


@pytest.mark.django_db
def test_second_run_updates_instead_of_inserting():
    stub = _StubProvider(jobs=[_job(ext="1", description="v1 " * 60)])
    registry = _registry_with(stub)
    companies = [ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme")]
    run_ats_discovery(companies, registry=registry, threshold=10_000)
    first = DiscoveredJob.objects.get()
    first_seen = first.first_seen_at
    stub._jobs = [_job(ext="1", description="v2 " * 60)]
    run2, metrics = run_ats_discovery(companies, registry=registry, threshold=10_000)
    assert DiscoveredJob.objects.count() == 1
    assert run2.duplicates == 1
    assert run2.unique_jobs == 0
    assert metrics["stub"].jobs_deduplicated == 1
    refreshed = DiscoveredJob.objects.get()
    assert refreshed.first_seen_at == first_seen
    assert "v2" in (refreshed.description or "")
    assert refreshed.sources.count() == 2


@pytest.mark.django_db
def test_dedup_prefers_provider_job_id_over_url():
    stub = _StubProvider(
        jobs=[_job(provider="stub", ext="9", canonical_url="https://jobs.example.com/changed")]
    )
    registry = _registry_with(stub)
    companies = [ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme")]
    DiscoveredJob.objects.create(
        provider="stub",
        external_job_id="9",
        canonical_url="https://jobs.example.com/old",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.DISCOVERED.value,
    )
    run_ats_discovery(companies, registry=registry, threshold=10_000)
    assert DiscoveredJob.objects.count() == 1


@pytest.mark.django_db
def test_dedup_falls_back_to_canonical_url_without_id():
    stub = _StubProvider(
        jobs=[_job(provider="stub", ext=None, canonical_url="https://jobs.example.com/same")]
    )
    registry = _registry_with(stub)
    companies = [ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme")]
    DiscoveredJob.objects.create(
        provider="stub",
        external_job_id=None,
        canonical_url="https://jobs.example.com/same",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.DISCOVERED.value,
    )
    # NULL external_job_id must not collide across providers/rows.
    run_ats_discovery(companies, registry=registry, threshold=10_000)
    assert DiscoveredJob.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    "terminal",
    [
        ApplicationState.SUBMITTED.value,
        ApplicationState.SUBMITTING.value,
        ApplicationState.FAILED.value,
        ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
        ApplicationState.REQUIRES_HUMAN.value,
        ApplicationState.BLOCKED.value,
    ],
)
def test_application_states_never_overwritten(terminal):
    existing = DiscoveredJob.objects.create(
        provider="stub",
        external_job_id="7",
        canonical_url="https://jobs.example.com/stub/7",
        title="Software Engineer",
        company="Acme",
        status=terminal,
        score=42.0,
    )
    stub = _StubProvider(jobs=[_job(ext="7")])
    registry = _registry_with(stub)
    companies = [ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme")]
    run_ats_discovery(companies, registry=registry, threshold=0)
    existing.refresh_from_db()
    assert existing.status == terminal
    assert existing.score == 42.0


@pytest.mark.django_db
def test_provider_failure_does_not_stop_others():
    good = _StubProvider(jobs=[_job(ext="1")])

    class _Failing(ATSProvider):
        name = "failing"

        def __init__(self):
            super().__init__(session=None, sleep=lambda s: None)
            self._session = None

        def discover_jobs(self, company, identifier):
            raise RuntimeError("board exploded")

        def normalize_posting(self, posting, *, company, identifier):
            return None

    failing = _Failing()
    registry = ATSProviderRegistry()
    registry.register("stub", lambda: good)
    registry.register("failing", lambda: failing)
    companies = [
        ATSCompany(name="Bad", ats_provider="failing", ats_identifier="bad"),
        ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme"),
    ]
    run, metrics = run_ats_discovery(companies, registry=registry, threshold=10_000)
    assert DiscoveredJob.objects.count() == 1
    assert run.failures == 1
    assert metrics["failing"].companies_failed == 1
    assert metrics["stub"].jobs_inserted == 1


@pytest.mark.django_db
def test_unknown_provider_counted_not_raised():
    registry = ATSProviderRegistry()  # empty: every provider unknown
    companies = [ATSCompany(name="Acme", ats_provider="nope", ats_identifier="x")]
    run, _ = run_ats_discovery(companies, registry=registry)
    assert run.failures == 1
    assert DiscoveredJob.objects.count() == 0


@pytest.mark.django_db
def test_upsert_returns_created_flag():
    company = ATSCompany(name="Acme", ats_provider="stub", ats_identifier="acme")
    job, created = upsert_job(_job(ext="5"), company, run_id="r1")
    assert created is True
    job2, created2 = upsert_job(_job(ext="5"), company, run_id="r1")
    assert created2 is False
    assert job.pk == job2.pk


@pytest.mark.django_db
def test_scaling_many_companies_bounded():
    stub = _StubProvider(jobs=[_job(ext="1")])
    registry = ATSProviderRegistry()
    registry.register("stub", lambda: stub)
    companies = [
        ATSCompany(name=f"C{i}", ats_provider="stub", ats_identifier=f"c{i}")
        for i in range(25)
    ]
    run, metrics = run_ats_discovery(companies, registry=registry, threshold=10_000)
    # Same provider_job_id across different board identifiers still dedups
    # by (provider, external_job_id) — the point is bounded, sequential
    # execution without explosion, not the count itself.
    assert metrics["stub"].companies_processed == 25
    assert run.status == "COMPLETED"
