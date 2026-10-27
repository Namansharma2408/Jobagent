"""Discovery runner: ledger, resume, restrictions and rate limits."""

from __future__ import annotations

import pytest

from apps.leadgen.discovery import register_query, run_search_plan
from apps.leadgen.models import (
    Contact,
    DiscoveryLedgerEntry,
    SearchQueryRecord,
)
from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RateLimitedError,
    RawContactRecord,
    SourceCapabilities,
    SourceError,
    SourceRestrictedError,
)


class StubAdapter(ContactSourceAdapter):
    name = "stub"
    type = "stub"
    capabilities = SourceCapabilities(bulk_extraction_allowed=True)

    def __init__(self, records=None, error=None, **kwargs):
        super().__init__({"name": "stub", "permission_basis": "licensed_provider"})
        self._records = records or []
        self._error = error
        self.calls = 0

    def fetch(self, query, *, dry_run=False):
        # No retry/backoff in the stub: the runner is under test, not the
        # transport.
        self.assert_can_execute()
        if dry_run:
            return FetchResult(checkpoint={"dry_run": True})
        return self._fetch(query)

    def _fetch(self, query):
        self.calls += 1
        if self._error is not None:
            raise self._error
        return FetchResult(records=list(self._records))


def _entries(count=1):
    """One narrow query per persona/title family."""
    from apps.leadgen.queries import QueryPlanEntry

    return [
        QueryPlanEntry(
            persona="tier_a_direct_technical_hiring",
            title_group=("engineering manager",),
            country="Germany",
            region="Europe",
            dialect="linkedin",
        )
        for _ in range(count)
    ]


def _record(index=0):
    return RawContactRecord(
        source_name="stub",
        source_record_id=f"r{index}",
        full_name=f"Person {index}",
        current_job_title="Engineering Manager",
        current_company_name="Acme",
        company_website="https://acme.example",
        profile_url=f"https://www.linkedin.com/in/person-{index}",
        employee_count_exact=200,
        industry="Software & SaaS",
        country="Germany",
    )


@pytest.mark.django_db
def test_a_query_run_is_recorded_in_the_ledger():
    adapter = StubAdapter(records=[_record(0)])
    summary = run_search_plan(adapter=adapter, entries=_entries())
    assert summary.queries_executed == 1
    assert summary.new_records == 1
    assert Contact.objects.count() == 1
    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.status == "completed"
    assert ledger.new_records == 1
    assert SearchQueryRecord.objects.get().status == "completed"


@pytest.mark.django_db
def test_an_empty_result_is_not_an_error():
    adapter = StubAdapter(records=[])
    summary = run_search_plan(adapter=adapter, entries=_entries())
    assert summary.queries_executed == 1
    assert summary.records_returned == 0
    assert summary.errors == []
    assert DiscoveryLedgerEntry.objects.get().status == "completed"


@pytest.mark.django_db
def test_a_restricted_source_is_blocked_not_retried():
    adapter = StubAdapter(error=SourceRestrictedError("not authorized"))
    summary = run_search_plan(adapter=adapter, entries=_entries())
    assert summary.queries_failed == 1
    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.status == "blocked"
    assert SearchQueryRecord.objects.get().status == "blocked"


@pytest.mark.django_db
def test_a_rate_limited_source_is_recorded():
    adapter = StubAdapter(error=RateLimitedError("slow down"))
    summary = run_search_plan(adapter=adapter, entries=_entries())
    assert summary.rate_limited is True
    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.rate_limited is True
    assert ledger.status == "rate_limited"


@pytest.mark.django_db
def test_a_failing_source_is_recorded_and_does_not_crash_the_run():
    adapter = StubAdapter(error=SourceError("boom"))
    summary = run_search_plan(adapter=adapter, entries=_entries())
    assert summary.queries_failed == 1
    assert summary.errors
    assert DiscoveryLedgerEntry.objects.get().status == "failed"


@pytest.mark.django_db
def test_resume_skips_a_completed_query():
    adapter = StubAdapter(records=[_record(0)])
    entries = _entries()
    run_search_plan(adapter=adapter, entries=entries)
    second = run_search_plan(adapter=adapter, entries=entries, resume=True)
    assert second.queries_skipped == 1
    assert second.queries_executed == 0
    assert adapter.calls == 1


@pytest.mark.django_db
def test_a_repeated_run_does_not_insert_the_same_contact_twice():
    adapter = StubAdapter(records=[_record(0)])
    entries = _entries()
    run_search_plan(adapter=adapter, entries=entries)
    run_search_plan(adapter=adapter, entries=entries)
    assert Contact.objects.count() == 1


@pytest.mark.django_db
def test_an_interrupted_run_can_be_resumed():
    adapter = StubAdapter(records=[_record(0)])
    entries = _entries()
    run_search_plan(adapter=adapter, entries=entries)

    # Simulate an interruption: the query is marked as running and the
    # ledger holds a checkpoint.
    query = SearchQueryRecord.objects.get()
    query.status = "running"
    query.save(update_fields=["status"])
    DiscoveryLedgerEntry.objects.create(
        query=query,
        source_name="stub",
        status="interrupted",
        checkpoint={"cursor": "abc"},
    )

    summary = run_search_plan(adapter=adapter, entries=entries, resume=True)
    assert summary.queries_executed == 1
    assert summary.queries_skipped == 0
    assert Contact.objects.count() == 1


@pytest.mark.django_db
def test_dry_run_writes_no_records():
    adapter = StubAdapter(records=[_record(0)])
    summary = run_search_plan(adapter=adapter, entries=_entries(), dry_run=True)
    assert summary.queries_executed == 1
    assert Contact.objects.count() == 0
    assert DiscoveryLedgerEntry.objects.count() == 0


@pytest.mark.django_db
def test_the_query_registry_is_idempotent():
    entries = _entries()
    first = register_query(entries[0], source_name="stub")
    second = register_query(entries[0], source_name="stub")
    assert first.query_id == second.query_id
    assert SearchQueryRecord.objects.count() == 1


@pytest.mark.django_db
def test_the_run_limit_is_respected():
    adapter = StubAdapter(records=[_record(0)])
    summary = run_search_plan(adapter=adapter, entries=_entries(3), limit=2)
    assert summary.queries_executed == 2
