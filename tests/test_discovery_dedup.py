"""Deduplication: source-level identity + conservative cross-source links."""

from __future__ import annotations

import pytest

from apps.discovery.ats import worker as ats_worker
from apps.discovery.ats.base import ATSProviderRegistry
from apps.discovery.models import DiscoveredJob, JobDiscoverySource
from apps.discovery.sources.engine import DiscoveryEngine, validate_report
from apps.discovery.sources.registry import create_source
from apps.discovery.sources.search import SearchRequest
from apps.pacing.state_machine import ApplicationState

from test_discovery_engine import _StubProvider, _job


def _register_pair(first, second):
    registry = ATSProviderRegistry()
    registry.register("alpha", lambda: first)
    registry.register("beta", lambda: second)
    create_source(name="Alpha", source_type="ats_company", provider="alpha",
                  identifier="a", discovery_method="public_json", priority=1)
    create_source(name="Beta", source_type="ats_company", provider="beta",
                  identifier="b", discovery_method="public_json", priority=2)
    return registry


def _alpha_job(**over):
    params = dict(provider="alpha", ext="1", company="Acme",
                  canonical_url="https://careers.acme.example/jobs/123")
    params.update(over)
    return _job(**params)


def _beta_job(**over):
    params = dict(provider="beta", ext="xyz", company="Acme",
                  canonical_url="https://careers.acme.example/jobs/123")
    params.update(over)
    return _job(**params)


@pytest.mark.django_db
def test_same_provider_job_id_repeats_collapse_to_one_row():
    from test_discovery_engine import _add, _engine_with

    _add("Board", "board")
    engine = _engine_with(
        _StubProvider(jobs=[_job(ext="1"), _job(ext="1")]), threshold=10
    )
    run, report = engine.execute(SearchRequest(query="software"))
    validate_report(run, report)
    assert DiscoveredJob.objects.count() == 1
    assert run.unique_jobs == 1
    assert run.duplicates == 1


@pytest.mark.django_db
def test_cross_source_same_url_links_without_merging():
    registry = _register_pair(
        _StubProvider(jobs=[_alpha_job()]),
        _StubProvider(jobs=[_beta_job()]),
    )
    engine = DiscoveryEngine(registry=registry, threshold=10)
    run, report = engine.execute(SearchRequest(query="software"))
    validate_report(run, report)
    # Both records survive with their own identity + status...
    assert DiscoveredJob.objects.count() == 2
    alpha = DiscoveredJob.objects.get(provider="alpha")
    beta = DiscoveredJob.objects.get(provider="beta")
    assert alpha.status == ApplicationState.QUEUED.value
    assert beta.status == ApplicationState.QUEUED.value
    # ...and the later row carries a traceable high-confidence pointer.
    link = beta.source_metadata.get("cross_source")
    assert link is not None
    assert link["duplicate_of"] == alpha.pk
    assert link["provider"] == "alpha"
    assert link["reason"] == "canonical_url_match"
    assert link["confidence"] == "high"
    assert "cross_source" not in (alpha.source_metadata or {})
    assert sum(o.get("cross_source_links", 0)
               for o in report["sources"]) == 1
    # Provenance of BOTH sources is preserved, with registry source ids.
    by_provider = {p.provider: p for p in JobDiscoverySource.objects.all()}
    assert set(by_provider) == {"alpha", "beta"}
    assert by_provider["alpha"].source_id is not None
    assert by_provider["beta"].source_id is not None


@pytest.mark.django_db
def test_cross_source_company_mismatch_is_candidate_only():
    registry = _register_pair(
        _StubProvider(jobs=[_alpha_job()]),
        _StubProvider(jobs=[_beta_job(company="Acme Subsidiary")]),
    )
    engine = DiscoveryEngine(registry=registry, threshold=10)
    engine.execute(SearchRequest(query="software"))
    beta = DiscoveredJob.objects.get(provider="beta")
    link = beta.source_metadata.get("cross_source")
    assert link is not None
    assert link["confidence"] == "candidate"
    assert beta.status == ApplicationState.QUEUED.value
    assert DiscoveredJob.objects.count() == 2


@pytest.mark.django_db
def test_title_similarity_alone_never_links():
    registry = _register_pair(
        _StubProvider(jobs=[_job(provider="alpha", ext="1",
                                 canonical_url="https://a.example/1")]),
        _StubProvider(jobs=[_job(provider="beta", ext="2",
                                 canonical_url="https://b.example/2")]),
    )
    engine = DiscoveryEngine(registry=registry, threshold=10)
    engine.execute(SearchRequest(query="software"))
    assert DiscoveredJob.objects.count() == 2
    for job in DiscoveredJob.objects.all():
        assert "cross_source" not in (job.source_metadata or {})


@pytest.mark.django_db
def test_link_helper_is_idempotent_and_status_safe():
    job = DiscoveredJob.objects.create(
        provider="alpha",
        external_job_id="1",
        canonical_url="https://x.example/1",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.SUBMITTED.value,
    )
    other = DiscoveredJob.objects.create(
        provider="beta",
        external_job_id="2",
        canonical_url="https://x.example/1",
        title="Software Engineer",
        company="Acme",
        status=ApplicationState.DISCOVERED.value,
    )
    link = ats_worker.link_cross_source_duplicates(other)
    assert link["duplicate_of"] == job.pk
    other.refresh_from_db()
    assert other.status == ApplicationState.DISCOVERED.value
    job.refresh_from_db()
    assert job.status == ApplicationState.SUBMITTED.value
