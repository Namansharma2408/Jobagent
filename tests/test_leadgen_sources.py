"""Source adapters: manual import, restrictions, rate limits and retries."""

from __future__ import annotations

import pytest

from apps.leadgen.sources.base import (
    RateLimitedError,
    RawContactRecord,
    RetryPolicy,
    SourceRestrictedError,
    UnauthorizedAccessError,
    unique_records,
)
from apps.leadgen.sources.csv_import import CsvImportAdapter, parse_csv_text
from apps.leadgen.sources.licensed_api import LicensedApiAdapter
from apps.leadgen.sources.registry import build_adapter, build_adapters


CSV_SAMPLE = """First Name,Last Name,Title,Current Company,Profile URL,Country,Company Size
Ada,Lovelace,Engineering Manager,Analytical Engines,https://www.linkedin.com/in/ada-lovelace,United Kingdom,51-200
Grace,Hopper,Technical Recruiter,Compilers Inc,https://www.linkedin.com/in/grace-hopper,United States,201-500
"""


def test_csv_import_parses_the_expected_fields():
    result = parse_csv_text(CSV_SAMPLE, source_name="csv_import")
    assert len(result.records) == 2
    first = result.records[0]
    assert first.full_name == "Ada Lovelace"
    assert first.current_job_title == "Engineering Manager"
    assert first.current_company_name == "Analytical Engines"
    assert first.country == "United Kingdom"
    assert first.employee_count_min == 51
    assert first.employee_count_max == 200


def test_csv_import_reports_malformed_rows():
    sample = CSV_SAMPLE + ",,,Engineering Manager,https://x.example,Germany,51-200\n"
    result = parse_csv_text(sample, source_name="csv_import")
    assert len(result.records) == 2
    assert result.errors
    assert "no person name" in result.errors[0]


def test_csv_import_handles_a_malformed_file_without_raising():
    result = parse_csv_text("not,a,valid\nrow", source_name="csv_import")
    assert result.records == []
    assert result.errors


def test_csv_import_tolerates_unknown_columns():
    sample = "Name,Title,Mystery Column\nAda,CTO,ignored\n"
    result = parse_csv_text(sample, source_name="csv_import")
    assert result.records[0].full_name == "Ada"


def test_csv_import_uses_the_source_record_id_when_present():
    sample = "Name,Title,Id\nAda,CTO,abc-123\n"
    result = parse_csv_text(sample, source_name="csv_import")
    assert result.records[0].source_record_id == "abc-123"


def test_manual_sources_refuse_automatic_execution():
    adapter = CsvImportAdapter({"name": "csv_import"})
    with pytest.raises(SourceRestrictedError):
        adapter.fetch(None)


def test_disabled_sources_are_refused():
    adapter = LicensedApiAdapter({"name": "licensed_api", "enabled": False})
    with pytest.raises(SourceRestrictedError):
        adapter.fetch(None)


def test_missing_credential_is_an_authorization_error(monkeypatch):
    monkeypatch.delenv("LEADGEN_TEST_TOKEN", raising=False)
    adapter = LicensedApiAdapter(
        {
            "name": "licensed_api",
            "token_env": "LEADGEN_TEST_TOKEN",
            "endpoint": "https://provider.example/search",
        }
    )
    with pytest.raises(UnauthorizedAccessError):
        adapter.fetch(object())


def test_registry_builds_adapters():
    adapters = build_adapters(
        [
            {"name": "csv_import", "type": "csv_import"},
            {"name": "linkedin_export", "type": "linkedin_export"},
            {"name": "licensed_api", "type": "licensed_api"},
        ]
    )
    assert set(adapters) == {"csv_import", "linkedin_export", "licensed_api"}
    assert adapters["linkedin_export"].name == "linkedin_export"


def test_registry_rejects_an_unknown_type():
    with pytest.raises(Exception):
        build_adapter({"name": "x", "type": "unknown"})


def test_retry_policy_retries_and_backs_off():
    attempts = {"count": 0}
    delays = []

    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RateLimitedError("slow down", retry_after=0.5)
        return "ok"

    policy = RetryPolicy(max_attempts=3, backoff_base_seconds=1.0)
    result = policy.run(flaky, sleep=delays.append)
    assert result == "ok"
    assert attempts["count"] == 3
    assert delays == [0.5, 2.0]


def test_retry_policy_gives_up_and_reraises():
    def always_fails():
        raise RateLimitedError("slow down")

    policy = RetryPolicy(max_attempts=2, backoff_base_seconds=0.0)
    with pytest.raises(RateLimitedError):
        policy.run(always_fails, sleep=lambda _seconds: None)


def test_unique_records_removes_repeated_source_ids():
    records = [
        RawContactRecord(source_name="s", source_record_id="1", full_name="A"),
        RawContactRecord(source_name="s", source_record_id="1", full_name="A"),
        RawContactRecord(source_name="s", source_record_id="2", full_name="B"),
    ]
    assert len(unique_records(records)) == 2


def test_licensed_api_maps_provider_fields():
    adapter = LicensedApiAdapter(
        {
            "name": "licensed_api",
            "token_env": "LEADGEN_TEST_TOKEN",
            "endpoint": "https://provider.example/search",
        }
    )
    row = {
        "id": "p1",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "title": "Engineering Manager",
        "company": "Analytical Engines",
        "profile_url": "https://www.linkedin.com/in/ada-lovelace",
        "country": "United Kingdom",
        "employees": 180,
    }
    record = adapter._to_record(row)
    assert record.source_record_id == "p1"
    assert record.full_name == "Ada Lovelace"
    assert record.employee_count_exact == 180


def test_licensed_api_reads_the_paginated_results():
    adapter = LicensedApiAdapter(
        {
            "name": "licensed_api",
            "token_env": "LEADGEN_TEST_TOKEN",
            "endpoint": "https://provider.example/search",
            "results_path": "data.results",
        }
    )
    payload = {"data": {"results": [{"id": "p1"}, {"id": "p2"}]}}
    rows = adapter._records_from(payload)
    assert len(rows) == 2
