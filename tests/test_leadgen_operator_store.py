"""The operator-store adapter: importing the records the operator owns.

The adapter reads what the project already collected with the
operator's own authorized session.  It performs no new collection and
it never runs automatically.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from apps.leadgen.sources.base import SourceRestrictedError
from apps.leadgen.sources.operator_store import (
    OperatorStoreAdapter,
    read_store_rows,
    rows_to_records,
)


CREATE_TABLE = """
CREATE TABLE linkedin_people_candidates (
    profile_url TEXT PRIMARY KEY,
    name TEXT,
    title TEXT,
    category TEXT,
    score INTEGER,
    reason TEXT,
    confidence REAL,
    company TEXT,
    company_url TEXT,
    source_page TEXT,
    discovered_at REAL,
    classified_at REAL,
    processed_at REAL,
    status TEXT,
    connection_state TEXT,
    last_error TEXT,
    exclusion_reason TEXT,
    request_timestamp REAL,
    metadata_json TEXT
)
"""


@pytest.fixture()
def store(tmp_path) -> Path:
    path = tmp_path / "store.db"
    connection = sqlite3.connect(path)
    connection.execute(CREATE_TABLE)
    connection.executemany(
        "INSERT INTO linkedin_people_candidates "
        "(profile_url, name, title, category, company, company_url, source_page, "
        " discovered_at, classified_at, status) VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (
                "https://www.linkedin.com/in/ada-lovelace/",
                "Ada Lovelace",
                "Engineering Manager",
                "TARGET",
                "analytical-engines",
                "https://www.linkedin.com/company/analytical-engines/",
                "https://www.linkedin.com/company/analytical-engines/people/",
                1791238608.9,
                1791242980.9,
                "classified",
            ),
            (
                "https://www.linkedin.com/in/nameless/",
                "",
                "",
                "TARGET",
                "acme",
                "https://www.linkedin.com/company/acme/",
                "https://www.linkedin.com/company/acme/people/",
                1791238608.9,
                None,
                "unknown",
            ),
        ],
    )
    connection.commit()
    connection.close()
    return path


def test_the_store_rows_are_read(store):
    rows = read_store_rows(store)
    assert len(rows) == 2
    assert rows[0]["name"] == "Ada Lovelace"


def test_a_missing_store_is_an_explanatory_error(tmp_path):
    with pytest.raises(FileNotFoundError) as excinfo:
        read_store_rows(tmp_path / "nope.db")
    assert "people store" in str(excinfo.value)


def test_a_missing_table_is_an_explanatory_error(store):
    with pytest.raises(FileNotFoundError) as excinfo:
        read_store_rows(store, table="does_not_exist")
    assert "does_not_exist" in str(excinfo.value)


def test_the_rows_become_contact_records(store):
    rows = read_store_rows(store)
    records = rows_to_records(rows, source_name="operator_store")
    # The row without a name is not a contact.
    assert len(records) == 1
    record = records[0]
    assert record.full_name == "Ada Lovelace"
    assert record.current_job_title == "Engineering Manager"
    assert record.profile_url == "https://www.linkedin.com/in/ada-lovelace/"
    assert record.current_company_name == "analytical-engines"
    assert record.company_linkedin_url == "https://www.linkedin.com/company/analytical-engines/"
    assert record.permission_basis == "user_provided_export"
    assert record.observed_at is not None


def test_the_adapter_is_a_manual_source(store):
    adapter = OperatorStoreAdapter({"name": "operator_store", "store_path": str(store)})
    with pytest.raises(SourceRestrictedError):
        adapter.fetch(None)


def test_the_adapter_imports_the_store(store):
    adapter = OperatorStoreAdapter({"name": "operator_store", "store_path": str(store)})
    result = adapter.import_file()
    assert len(result.records) == 1
    assert result.errors  # the nameless row is reported
    assert "no person name" in result.errors[0]
    assert result.checkpoint["rows_read"] == 2
    assert result.checkpoint["records_imported"] == 1


def test_the_adapter_can_write_a_csv_export(store, tmp_path):
    adapter = OperatorStoreAdapter({"name": "operator_store", "store_path": str(store)})
    path, count = adapter.export_to_csv(tmp_path / "export.csv")
    assert count == 2
    text = path.read_text(encoding="utf-8")
    assert "Ada Lovelace" in text
    assert "profile_url" in text


def test_the_csv_export_can_be_imported_back(store, tmp_path):
    adapter = OperatorStoreAdapter({"name": "operator_store", "store_path": str(store)})
    path, _count = adapter.export_to_csv(tmp_path / "export.csv")
    result = adapter.import_file(path)
    assert len(result.records) == 1
    assert result.records[0].full_name == "Ada Lovelace"
