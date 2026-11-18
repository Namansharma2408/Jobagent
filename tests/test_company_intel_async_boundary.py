"""Regression tests for the async/sync execution boundary in company_intel.

Background: Playwright's *sync* façade marks its own thread with a running
event loop in thread-local storage, which makes Django's ``async_unsafe``
guard raise ``SynchronousOnlyOperation`` for any ORM call in that thread —
even though no asyncio code is running. These tests pin down the boundary:

* the management command keeps the browser in a dedicated worker thread and
  the main thread ORM-clean;
* persistence units are safe from plain sync threads, loop-marked threads
  and real async orchestration contexts;
* transactions, dry-run and idempotency semantics are unchanged.

No network, no browser (the live path is exercised through a fake fetcher).
"""

from __future__ import annotations

import asyncio
import io
import threading
from pathlib import Path

import pytest
from django.core.management import call_command, CommandError

from apps.company_intel import opportunities
from apps.company_intel.discovery import (
    async_sync_from_adapter,
    collect_in_thread,
    collect_sightings,
    persist_discovery_results,
    sync_from_adapter,
)
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanySource,
    CompanySourceRecord,
    JobSourceReference,
)
from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter
from apps.discovery.models import DiscoveredJob
from apps.leadgen.models import Company

FIXTURES = Path(__file__).parent / "fixtures" / "company_intel"


def fixture_fetch(name: str):
    payload = (FIXTURES / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch


@pytest.fixture
def source(db):
    return CompanySource.objects.create(
        provider="workatastartup",
        name="waas-directory",
        title="Work at a Startup — directory",
        base_url="https://www.workatastartup.com/companies",
    )


def _directory_adapter() -> WorkAtAStartupAdapter:
    return WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))


class _FakeLiveFetcher:
    """Stand-in for the browser-backed fetcher, used as a context manager."""

    def __init__(
        self,
        exc: Exception | None = None,
        record: list | None = None,
    ) -> None:
        self._exc = exc
        self._record = record

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def __call__(self, url: str) -> str:
        if self._record is not None:
            self._record.append(threading.current_thread() is threading.main_thread())
        if self._exc is not None:
            raise self._exc
        return (FIXTURES / "main-page.html").read_text(encoding="utf-8")


def _call(*args, **kwargs) -> str:
    out = io.StringIO()
    call_command(*args, stdout=out, stderr=io.StringIO(), **kwargs)
    return out.getvalue()


# ---------------------------------------------------------------------
# 1. Discovery called from a normal synchronous management command
# ---------------------------------------------------------------------


@pytest.mark.django_db
def test_management_command_from_file_sync_path(source, tmp_path):
    capture = tmp_path / "capture.html"
    capture.write_text((FIXTURES / "main-page.html").read_text(encoding="utf-8"))
    _call(
        "company_intel_discover",
        "--from-file",
        str(capture),
        "--ingest-jobs",
    )
    assert Company.objects.count() == 8
    assert CompanySourceRecord.objects.count() == 8
    assert DiscoveredJob.objects.filter(provider="workatastartup").count() > 0
    source.refresh_from_db()
    assert source.health_status == "healthy"


@pytest.mark.django_db
def test_live_collection_runs_in_worker_thread_and_main_thread_stays_clean(
    source, monkeypatch
):
    """The reported bug: the browser in the main thread marked its TLS with
    a running loop, so the persistence phase died with
    SynchronousOnlyOperation. With the browser faked, the collection must
    still happen off the main thread, the command must complete, and the
    main thread must carry no loop marker afterwards."""
    threads_seen: list[bool] = []
    fake = _FakeLiveFetcher(record=threads_seen)

    monkeypatch.setattr(
        "apps.company_intel.sources.waas_site.waas_browser_fetcher",
        lambda *, headless=None: fake,
    )
    _call("company_intel_discover", "--limit", "2")
    assert threads_seen, "fake fetcher was never called"
    assert threads_seen[0] is False  # fetch ran in the worker thread
    with pytest.raises(RuntimeError):
        asyncio.get_running_loop()  # main thread must stay ORM-safe
    assert Company.objects.count() == 2
    assert CompanySourceRecord.objects.count() == 2


# ---------------------------------------------------------------------
# 2. Discovery initiated from an asynchronous orchestration context
# ---------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_async_sync_from_adapter_from_async_context(source):
    async def scenario():
        return await async_sync_from_adapter(_directory_adapter(), source=source)

    stats = asyncio.run(scenario())
    assert stats.companies_seen == 8
    assert stats.companies_created == 8
    assert Company.objects.count() == 8
    assert CompanySourceRecord.objects.count() == 8


@pytest.mark.django_db(transaction=True)
def test_persist_from_running_loop_thread(source):
    """Persistence directly from an async orchestration context: the ORM
    phase must not see the loop marker of the event-loop thread."""
    adapter = _directory_adapter()

    async def scenario() -> None:
        collection = collect_sightings(adapter, limit=None, fetch_details=False)
        stats = persist_discovery_results(source=source, collection=collection)
        assert stats.companies_created == 8

    asyncio.run(scenario())
    assert Company.objects.count() == 8


@pytest.mark.django_db(transaction=True)
def test_sync_from_adapter_inside_running_loop(source):
    """Direct (non-async_sync_from_adapter) call from a marked thread."""

    async def scenario():
        return sync_from_adapter(_directory_adapter(), source=source)

    stats = asyncio.run(scenario())
    assert stats.companies_seen == 8
    assert stats.companies_created == 8


# ---------------------------------------------------------------------
# 3–5. Persistence: companies, provenance, jobs
# ---------------------------------------------------------------------


@pytest.mark.django_db
def test_company_and_provenance_persistence(source):
    stats = sync_from_adapter(_directory_adapter(), source=source)
    assert stats.records_written == 8
    finku = Company.objects.get(name="Finku")
    record = CompanySourceRecord.objects.get(
        source=source, source_record_id="finku"
    )
    assert record.company == finku
    assert record.yc_batch == "W22"
    assert record.visible_jobs == 2
    assert len(record.payload_hash or "") == 64
    assert isinstance(record.raw_payload, dict)
    assert record.raw_payload.get("jobs"), "expected jobs in raw payload"
    assert record.observed_at is not None


@pytest.mark.django_db
def test_job_ingestion_creates_jobs_opportunities_and_references(source):
    stats = sync_from_adapter(_directory_adapter(), source=source, ingest_jobs=True)
    assert stats.jobs_seen == 14
    assert stats.jobs_ingested > 0
    assert DiscoveredJob.objects.filter(provider="workatastartup").count() > 0
    assert CompanyJobOpportunity.objects.count() > 0
    assert JobSourceReference.objects.filter(provider="workatastartup").count() > 0


# ---------------------------------------------------------------------
# 6. Transaction rollback on persistence failure
# ---------------------------------------------------------------------


@pytest.mark.django_db
def test_persistence_failure_rolls_back_company_and_record(source, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("record insert exploded")

    monkeypatch.setattr("apps.company_intel.discovery.record_sighting", boom)
    stats = sync_from_adapter(_directory_adapter(), source=source, ingest_jobs=True)
    assert len(stats.errors) == 8
    assert Company.objects.count() == 0
    assert CompanySourceRecord.objects.count() == 0
    assert DiscoveredJob.objects.count() == 0
    assert CompanyJobOpportunity.objects.count() == 0


@pytest.mark.django_db
def test_single_company_ingest_failure_rolls_back_only_that_company(
    source, monkeypatch
):
    """One company's failure is contained: its writes (company, record,
    jobs) roll back atomically while the other companies persist."""
    real_ingest = opportunities._ingest_waas_jobs

    def boom(jobs, *, company, source, run_id, **kwargs):
        if company.name == "Finku":
            raise RuntimeError("ingest exploded")
        return real_ingest(jobs, company=company, source=source, run_id=run_id)

    monkeypatch.setattr(opportunities, "_ingest_waas_jobs", boom)
    stats = sync_from_adapter(_directory_adapter(), source=source, ingest_jobs=True)
    assert any("persist:finku:" in error for error in stats.errors)
    assert not Company.objects.filter(name="Finku").exists()
    assert not CompanySourceRecord.objects.filter(source_record_id="finku").exists()
    # The other companies committed normally, jobs included.
    assert Company.objects.count() == 7
    assert DiscoveredJob.objects.filter(provider="workatastartup").count() > 0


# ---------------------------------------------------------------------
# 7. Repeated discovery is idempotent
# ---------------------------------------------------------------------


@pytest.mark.django_db
def test_repeated_discovery_with_jobs_is_idempotent(source):
    first = sync_from_adapter(_directory_adapter(), source=source, ingest_jobs=True)
    second = sync_from_adapter(_directory_adapter(), source=source, ingest_jobs=True)
    assert first.companies_created == 8
    assert second.companies_created == 0
    assert second.companies_updated == 8
    assert Company.objects.count() == 8
    assert CompanySourceRecord.objects.count() == 8
    jobs_after_first = DiscoveredJob.objects.count()
    opportunities_after_first = CompanyJobOpportunity.objects.count()
    references_after_first = JobSourceReference.objects.count()
    assert jobs_after_first > 0
    sync_from_adapter(_directory_adapter(), source=source, ingest_jobs=True)
    assert DiscoveredJob.objects.count() == jobs_after_first
    assert CompanyJobOpportunity.objects.count() == opportunities_after_first
    assert JobSourceReference.objects.count() == references_after_first


# ---------------------------------------------------------------------
# 8. Browser discovery failure (live path through a failing fake fetcher)
# ---------------------------------------------------------------------


@pytest.mark.django_db
def test_live_browser_failure_marks_source_and_raises_command_error(
    source, monkeypatch
):
    from apps.company_intel.sources.base import SourceError

    fake = _FakeLiveFetcher(
        exc=SourceError("navigation_failed", "boom", retryable=True)
    )
    monkeypatch.setattr(
        "apps.company_intel.sources.waas_site.waas_browser_fetcher",
        lambda *, headless=None: fake,
    )
    with pytest.raises(CommandError):
        _call("company_intel_discover")
    source.refresh_from_db()
    assert source.consecutive_failures == 1
    assert source.health_status == "degraded"
    assert "boom" in (source.checkpoint or {})["last_error"]
    assert Company.objects.count() == 0


# ---------------------------------------------------------------------
# 9. Dry-run behavior
# ---------------------------------------------------------------------


@pytest.mark.django_db
def test_dry_run_via_command_writes_nothing(source, tmp_path):
    capture = tmp_path / "capture.html"
    capture.write_text((FIXTURES / "main-page.html").read_text(encoding="utf-8"))
    _call(
        "company_intel_discover",
        "--from-file",
        str(capture),
        "--dry-run",
        "--ingest-jobs",
    )
    assert Company.objects.count() == 0
    assert CompanySourceRecord.objects.count() == 0
    assert DiscoveredJob.objects.count() == 0
    assert CompanyJobOpportunity.objects.count() == 0


@pytest.mark.django_db(transaction=True)
def test_dry_run_from_async_context_writes_nothing(source):
    async def scenario():
        return await async_sync_from_adapter(
            _directory_adapter(), source=source, dry_run=True, ingest_jobs=True
        )

    stats = asyncio.run(scenario())
    assert stats.companies_seen == 8
    assert Company.objects.count() == 0
    assert DiscoveredJob.objects.count() == 0


def test_collect_in_thread_propagates_factory_exception():
    class Boom(RuntimeError):
        pass

    def factory():
        raise Boom("worker exploded")

    with pytest.raises(Boom):
        collect_in_thread(factory)
