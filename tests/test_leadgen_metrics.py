"""The discovery metrics, the source yield and the eligibility audit.

The metrics are the numbers a run reports about itself; the source
yield says which source produced them; the eligibility audit re-checks
that every eligible contact really passes every hard gate.
"""

from __future__ import annotations

import pytest

from apps.leadgen.exports import (
    audit_eligible_contacts,
    build_source_yield_report,
)
from apps.leadgen.models import (
    PERSONA_TIER_A,
    VERIFICATION_VERIFIED,
    Company,
    Contact,
    ContactSourceRecord,
    DiscoveryLedgerEntry,
    SearchQueryRecord,
)


pytestmark = pytest.mark.django_db


def _company(name: str = "Analytical Engines", *, size: int | None = 350) -> Company:
    company = Company.objects.create(
        key="domain:analytical-engines.example",
        name=name,
        normalized_name=name.lower(),
        website="https://analytical-engines.example",
        domain="analytical-engines.example",
        employee_count_exact=size,
        size_confidence="exact" if size else "unknown",
        size_source="https://en.wikipedia.org/wiki/Analytical_Engines" if size else "",
    )
    return company


def _contact(company: Company, **kwargs) -> Contact:
    contact = Contact.objects.create(
        full_name=kwargs.pop("full_name", "Ada Lovelace"),
        normalized_name=kwargs.pop("normalized_name", "ada lovelace"),
        current_job_title=kwargs.pop("current_job_title", "Engineering Manager"),
        normalized_job_title=kwargs.pop("normalized_job_title", "engineering manager"),
        persona_category=kwargs.pop("persona_category", PERSONA_TIER_A),
        linkedin_profile_url=kwargs.pop(
            "linkedin_profile_url", "https://www.linkedin.com/in/ada-lovelace"
        ),
        linkedin_public_identifier=kwargs.pop("linkedin_public_identifier", "ada-lovelace"),
        company=company,
        current_company_name=company.name,
        employee_count_exact=company.employee_count_exact,
        company_size_confidence=company.size_confidence,
        company_size_source=company.size_source,
        verification_status=kwargs.pop("verification_status", VERIFICATION_VERIFIED),
        source_name=kwargs.pop("source_name", "web_discovery"),
        source_record_id=kwargs.pop(
            "source_record_id", "https://www.linkedin.com/in/ada-lovelace"
        ),
        **kwargs,
    )
    return contact


# ---------------------------------------------------------------------------
# The metrics
# ---------------------------------------------------------------------------


def test_the_ledger_keeps_the_metrics_of_one_execution():
    entry = DiscoveryLedgerEntry.objects.create(
        source_name="web_discovery",
        status="completed",
        requests_made=12,
        pages_fetched=3,
        records_returned=9,
        metrics={
            "requests": 12,
            "pages": 3,
            "raw_urls": 40,
            "valid_linkedin_urls": 9,
            "unique_profiles": 9,
            "named_profiles": 7,
            "relevant_roles": 4,
            "resolved_companies": 2,
            "verified_company_sizes": 1,
        },
    )
    stored = DiscoveryLedgerEntry.objects.get(pk=entry.pk)
    assert stored.metrics["valid_linkedin_urls"] == 9
    assert stored.metrics["named_profiles"] == 7
    assert stored.metrics["verified_company_sizes"] == 1


def test_the_adapter_publishes_its_metrics():
    from apps.leadgen.sources.web_toolkit import HttpOutcome
    from apps.leadgen.sources.public_indexes import (
        DuckDuckGoHtmlIndexAdapter,
    )

    class FakeFetcher:
        def __init__(self):
            self.requests_made = 0

        def get(self, url, *, params=None, protection_markers=None, protection_attempts=None):
            self.requests_made += 1
            return HttpOutcome(
                url=url,
                final_url=url,
                status=200,
                text=(
                    '<a href="https://www.linkedin.com/in/ada-lovelace">'
                    "Ada Lovelace - Engineering Manager at Analytical Engines | LinkedIn"
                    "</a>"
                ),
            )

    adapter = DuckDuckGoHtmlIndexAdapter(
        {"name": "index_duckduckgo_html", "type": "index_duckduckgo_html"}
    )
    adapter._fetcher = FakeFetcher()

    from apps.leadgen.queries import QueryPlanEntry

    entry = QueryPlanEntry(
        persona=PERSONA_TIER_A,
        title_group=("engineering manager",),
        dialect="web",
    )
    entry.filters = {}

    result = adapter.fetch_people_page(entry)
    assert len(result.records) == 1
    metrics = adapter.metrics_snapshot()
    assert metrics["valid_linkedin_urls"] == 1
    assert metrics["named_profiles"] == 1
    assert metrics["relevant_roles"] == 1
    assert metrics["unique_profiles"] == 1


# ---------------------------------------------------------------------------
# The source yield
# ---------------------------------------------------------------------------


def test_the_source_yield_reports_the_access_verdict_and_the_yield():
    company = _company()
    _contact(company)
    ContactSourceRecord.objects.create(
        contact=company.contacts.first(),
        source_name="web_discovery",
        source_record_id="https://www.linkedin.com/in/ada-lovelace",
        permission_basis="public_web",
    )
    DiscoveryLedgerEntry.objects.create(
        source_name="web_discovery",
        status="completed",
        requests_made=10,
        pages_fetched=2,
        records_returned=1,
        metrics={
            "requests": 10,
            "pages": 2,
            "raw_urls": 5,
            "valid_linkedin_urls": 1,
            "unique_profiles": 1,
            "named_profiles": 1,
            "relevant_roles": 1,
            "resolved_companies": 1,
            "verified_company_sizes": 1,
        },
    )
    report = build_source_yield_report()
    row = next(item for item in report["sources"] if item["source"] == "web_discovery")
    assert row["valid_linkedin_urls"] == 1
    assert row["named_profiles"] == 1
    assert row["relevant_roles"] == 1
    assert row["resolved_companies"] == 1
    assert row["verified_company_sizes"] == 1
    assert row["eligible_contacts"] == 1
    assert row["verdict"] == "productive"


def test_the_source_yield_reports_a_blocked_source():
    query = SearchQueryRecord.objects.create(
        source_name="index_duckduckgo_html",
        persona=PERSONA_TIER_A,
        query_text='site:linkedin.com/in/ "cto"',
        status="blocked",
        checkpoint={
            "refusal": {
                "host": "html.duckduckgo.com",
                "status": 202,
                "category": "access_protection",
                "reason": "the index answered with its access-protection page",
            }
        },
    )
    assert query.status == "blocked"
    report = build_source_yield_report()
    row = next(
        item for item in report["sources"] if item["source"] == "index_duckduckgo_html"
    )
    assert row["access_status"] == "blocked"
    assert row["access_host"] == "html.duckduckgo.com"
    assert row["access_http_status"] == 202
    assert row["access_failure_category"] == "access_protection"


def test_a_source_that_only_lists_employers_is_not_called_productive():
    DiscoveryLedgerEntry.objects.create(
        source_name="wikipedia_directory",
        status="completed",
        requests_made=40,
        pages_fetched=12,
        metrics={
            "requests": 40,
            "pages": 12,
            "resolved_companies": 12,
            "verified_company_sizes": 9,
        },
    )
    report = build_source_yield_report()
    row = next(item for item in report["sources"] if item["source"] == "wikipedia_directory")
    assert row["resolved_companies"] == 12
    assert row["verified_company_sizes"] == 9
    assert row["verdict"] == "employer_only"


# ---------------------------------------------------------------------------
# The eligibility audit
# ---------------------------------------------------------------------------


def test_a_clean_eligible_contact_passes_the_audit():
    company = _company()
    contact = _contact(company)
    audit = audit_eligible_contacts([contact])
    assert audit["ok"] is True
    assert audit["eligible_checked"] == 1
    assert audit["problems"] == 0


def test_an_eligible_contact_without_size_evidence_is_reported():
    company = _company(size=None)
    company.size_source = ""
    company.save()
    contact = _contact(company)
    # the contact claims a size it cannot show the evidence for
    contact.employee_count_exact = 300
    contact.save()
    audit = audit_eligible_contacts([contact])
    assert audit["ok"] is False
    assert audit["problems"] == 1
    issues = audit["details"][0]["issues"]
    assert "no company-size evidence URL" in issues


def test_an_eligible_contact_without_a_profile_url_is_reported():
    company = _company()
    contact = _contact(company, linkedin_profile_url="", linkedin_public_identifier="")
    contact.save()
    audit = audit_eligible_contacts([contact])
    assert audit["ok"] is False
    assert "no professional profile URL" in audit["details"][0]["issues"]
