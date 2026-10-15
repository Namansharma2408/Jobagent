import pytest

from apps.discovery.filtering import FilterConfig
from apps.discovery.models import DiscoveredJob, DiscoveryRun
from apps.discovery.planner import SearchQuery
from apps.discovery.providers.base import RawJob
from apps.discovery.providers.fake import FakeDiscoveryProvider
from apps.discovery.service import run_discovery
from apps.pacing.state_machine import ApplicationState


def _job(url, **kw):
    return RawJob(
        provider="fake",
        url=url,
        title=kw.get("title", "Software Engineer"),
        company=kw.get("company", "Example Systems"),
        description=kw.get("description", "x" * 300),
        location=kw.get("location", "Remote"),
        employment_type=kw.get("employment_type", "full-time"),
        external_job_id=kw.get("external_job_id"),
    )


@pytest.mark.django_db
def test_pipeline_stores_ready_and_filtered():
    provider = FakeDiscoveryProvider(
        [
            _job("https://x/1?utm_source=y", external_job_id="1"),
            _job("https://x/2", title="Internship", external_job_id="2"),
        ]
    )
    plan = [SearchQuery(provider="fake", keywords=("software",))]
    run = run_discovery(
        plan=plan,
        providers={"fake": provider},
        filter_config=FilterConfig(excluded_titles=("internship",)),
        threshold=50,
    )
    assert run.unique_jobs == 2
    assert run.filtered == 1
    assert DiscoveredJob.objects.count() == 2
    statuses = set(DiscoveredJob.objects.values_list("status", flat=True))
    assert ApplicationState.FILTERED.value in statuses
    assert ApplicationState.QUEUED.value in statuses


@pytest.mark.django_db
def test_pipeline_rerun_deduplicates():
    provider = FakeDiscoveryProvider([_job("https://x/1", external_job_id="1")])
    plan = [SearchQuery(provider="fake", keywords=("software",))]
    run_discovery(plan=plan, providers={"fake": provider}, threshold=50)
    run2 = run_discovery(plan=plan, providers={"fake": provider}, threshold=50)
    assert DiscoveredJob.objects.count() == 1
    assert run2.duplicates == 1
    assert run2.unique_jobs == 0
    # provenance preserved across runs
    job = DiscoveredJob.objects.get()
    assert job.sources.count() == 2
    assert DiscoveryRun.objects.count() == 2
