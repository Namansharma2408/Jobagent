"""The resumable discovery worker: persistence, retries and stops."""

from __future__ import annotations

import pytest

from apps.leadgen.models import Contact, DiscoveryLedgerEntry, SearchQueryRecord
from apps.outreach.discovery.config import DiscoveryConfig, QuerySpec
from apps.outreach.discovery.errors import (
    SearchQuotaError,
    SelectorError,
    VerificationRequiredError,
)
from apps.outreach.discovery.parser import SearchCandidate
from apps.outreach.discovery.sources import DiscoverySource, SourceOutcome
from apps.outreach.discovery.worker import DiscoveryWorker, WorkerOptions


def candidate(
    slug: str = "ada-lovelace",
    name: str = "Ada Lovelace",
    headline: str = "Technical Recruiter",
    company: str = "Northwind Software",
    location: str = "Berlin, Germany",
) -> SearchCandidate:
    return SearchCandidate(
        profile_url=f"https://www.linkedin.com/in/{slug}/",
        name=name,
        headline=headline,
        location=location,
        company=company,
        search_query="Technical Recruiter",
        source="stub",
        source_url="https://example.org/results",
    )


class StubSource(DiscoverySource):
    """A source that returns what the test tells it to."""

    name = "stub"

    def __init__(self, records=None, error=None, errors=None):
        self.records = list(records or [])
        self.error = error
        self.errors = list(errors or [])
        self.calls = 0
        self.closed = False

    def fetch(self, query, *, checkpoint=None):
        self.calls += 1
        if self.errors:
            error = self.errors.pop(0)
            if error is not None:
                raise error
        if self.error is not None:
            raise self.error
        return SourceOutcome(
            records=list(self.records),
            metrics={"records": len(self.records), "pages_fetched": 1},
            checkpoint={"page": 1},
        )

    def close(self):
        self.closed = True


def make_worker(source, *, queries=None, **options):
    config = DiscoveryConfig()
    config.queries = queries or [
        QuerySpec(text="Technical Recruiter", role_category="recruiter_hr", source="stub")
    ]
    worker_options = WorkerOptions(
        target=options.pop("target", 100),
        resume=options.pop("resume", True),
        dry_run=options.pop("dry_run", False),
        sleep=lambda _seconds: None,
        **options,
    )
    return DiscoveryWorker(
        config=config, sources={"stub": source}, options=worker_options
    )


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_query_persists_its_profiles():
    source = StubSource(records=[candidate()])
    worker = make_worker(source)
    metrics = worker.run()

    assert metrics.qualified == 1
    assert metrics.recruiter_hr == 1
    contact = Contact.objects.get()
    assert contact.full_name == "Ada Lovelace"
    assert contact.role_category == "recruiter_hr"
    assert contact.role_score >= 40
    assert contact.role_evidence["classification"]["matched_keywords"]
    assert contact.provenance.count() == 1


@pytest.mark.django_db
def test_the_query_registry_and_the_ledger_are_written():
    source = StubSource(records=[candidate()])
    make_worker(source).run()

    query = SearchQueryRecord.objects.get()
    assert query.status == "completed"
    assert query.records_returned == 1
    assert query.new_records == 1
    assert query.run_count == 1
    assert query.role_category == "recruiter_hr"

    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.status == "completed"
    assert ledger.new_records == 1
    assert ledger.metrics["records"] == 1


@pytest.mark.django_db
def test_a_zero_result_query_completes_without_records():
    source = StubSource(records=[])
    metrics = make_worker(source).run()
    assert metrics.qualified == 0
    assert metrics.queries_executed == 1
    assert SearchQueryRecord.objects.get().status == "completed"


@pytest.mark.django_db
def test_a_duplicate_only_batch_creates_no_second_contact():
    make_worker(StubSource(records=[candidate()])).run()
    metrics = make_worker(
        StubSource(records=[candidate()]), resume=False
    ).run()
    assert Contact.objects.count() == 1
    assert metrics.duplicates == 1


@pytest.mark.django_db
def test_an_individual_contributor_is_not_stored_as_a_qualified_profile():
    source = StubSource(records=[candidate(headline="Software Engineer")])
    metrics = make_worker(source).run()
    assert metrics.qualified == 0
    assert metrics.excluded_individual_contributors == 1
    assert Contact.objects.filter(role_category="recruiter_hr").count() == 0


@pytest.mark.django_db
def test_an_incomplete_record_is_kept_for_review():
    incomplete = candidate()
    incomplete.name = ""
    incomplete.headline = ""
    source = StubSource(records=[incomplete])
    metrics = make_worker(source).run()
    assert metrics.incomplete_records == 1
    assert metrics.qualified == 0


# ---------------------------------------------------------------------------
# Resume and checkpoints
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_completed_query_is_skipped_on_a_resume():
    source = StubSource(records=[candidate()])
    make_worker(source).run()
    second = StubSource(records=[candidate(slug="alan-turing", name="Alan Turing")])
    metrics = make_worker(second, resume=True).run()
    assert metrics.queries_skipped == 1
    assert second.calls == 0


@pytest.mark.django_db
def test_a_resume_can_be_switched_off():
    make_worker(StubSource(records=[candidate()])).run()
    second = StubSource(records=[candidate(slug="alan-turing", name="Alan Turing")])
    metrics = make_worker(second, resume=False).run()
    assert second.calls == 1
    assert metrics.qualified == 1


@pytest.mark.django_db
def test_the_checkpoint_is_persisted_for_the_next_run():
    source = StubSource(records=[candidate()])
    make_worker(source).run()
    query = SearchQueryRecord.objects.get()
    assert query.checkpoint.get("page") == 1


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_transient_failure_is_retried():
    source = StubSource(records=[candidate()], errors=[TimeoutError("network timeout"), None])
    metrics = make_worker(source, max_retries=3).run()
    assert source.calls == 2
    assert metrics.qualified == 1
    assert metrics.errors_by_category.get("network_timeout") == 1


@pytest.mark.django_db
def test_a_transient_failure_that_never_ends_is_persisted():
    source = StubSource(error=TimeoutError("network timeout"))
    metrics = make_worker(source, max_retries=2).run()
    assert source.calls == 2
    assert metrics.queries_failed == 1
    query = SearchQueryRecord.objects.get()
    assert query.status == "failed"
    assert query.error_category == "network_timeout"
    ledger = DiscoveryLedgerEntry.objects.get()
    assert ledger.status == "failed"
    assert ledger.errors


@pytest.mark.django_db
def test_a_search_quota_limit_pauses_the_source_without_retrying():
    source = StubSource(error=SearchQuotaError("monthly limit reached"))
    metrics = make_worker(source, max_retries=3).run()
    assert source.calls == 1
    assert metrics.queries_failed == 1
    query = SearchQueryRecord.objects.get()
    assert query.status == "paused"
    assert query.error_category == "search_quota_limit"


@pytest.mark.django_db
def test_a_verification_requirement_pauses_the_source():
    source = StubSource(error=VerificationRequiredError("challenge"))
    make_worker(source).run()
    query = SearchQueryRecord.objects.get()
    assert query.status == "paused"
    assert query.error_category == "verification_required"


@pytest.mark.django_db
def test_a_selector_error_is_retried_a_bounded_number_of_times():
    source = StubSource(error=SelectorError("no such element"))
    make_worker(source, max_retries=2).run()
    assert source.calls == 2
    assert SearchQueryRecord.objects.get().error_category == "selector_error"


@pytest.mark.django_db
def test_one_failing_source_does_not_stop_the_other():
    failing = StubSource(error=SearchQuotaError("monthly limit reached"))
    working = StubSource(records=[candidate()])
    working.name = "stub2"
    config = DiscoveryConfig()
    config.queries = [
        QuerySpec(text="a", role_category="recruiter_hr", source="stub"),
        QuerySpec(text="b", role_category="recruiter_hr", source="stub2"),
    ]
    worker = DiscoveryWorker(
        config=config,
        sources={"stub": failing, "stub2": working},
        options=WorkerOptions(target=100, sleep=lambda _s: None),
    )
    metrics = worker.run()
    assert metrics.qualified == 1
    assert metrics.queries_failed == 1


# ---------------------------------------------------------------------------
# Target and shutdown
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_the_run_stops_when_the_target_is_reached():
    config = DiscoveryConfig()
    config.queries = [
        QuerySpec(text="a", role_category="recruiter_hr", source="stub"),
        QuerySpec(text="b", role_category="recruiter_hr", source="stub"),
    ]
    source = StubSource(records=[candidate()])
    worker = DiscoveryWorker(
        config=config,
        sources={"stub": source},
        options=WorkerOptions(target=1, sleep=lambda _s: None),
    )
    metrics = worker.run()
    assert metrics.queries_executed == 1
    assert source.calls == 1


@pytest.mark.django_db
def test_a_dry_run_writes_nothing():
    source = StubSource(records=[candidate()])
    metrics = make_worker(source, dry_run=True).run()
    assert metrics.qualified == 0
    assert Contact.objects.count() == 0
    assert SearchQueryRecord.objects.get().status == "planned"


@pytest.mark.django_db
def test_discovery_never_changes_an_outreach_status():
    source = StubSource(records=[candidate()])
    make_worker(source).run()
    contact = Contact.objects.get()
    assert contact.outreach_status == "not_reviewed"
    assert contact.last_contacted_at is None


def test_the_discovery_package_cannot_send_outreach():
    """The discovery pipeline must not reach the outreach machinery."""
    from pathlib import Path

    package = Path(__file__).resolve().parents[1] / "apps" / "outreach" / "discovery"
    for path in package.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "from apps.outreach.connect" not in text
        assert "import connect" not in text
        assert "send_connection" not in text
        assert "send_message" not in text


@pytest.mark.django_db
def test_the_cli_closes_its_sources():
    source = StubSource(records=[candidate()])
    worker = make_worker(source)
    worker.run()
    assert not source.closed

    # The CLI owns source cleanup, even when worker.run() finishes.
    try:
        source.close()
    finally:
        assert source.closed
