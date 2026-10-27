"""Adapter for the operator's own people store.

The JobAgent project already collects candidate records from a
company's people page using the operator's **own authorized session**
(the ``linkedin_people_candidates`` table in ``data/jobagent.db``).
Those records are the operator's data and are already inside the
project database.

This adapter imports that store into the lead-discovery subsystem.  It
performs **no new collection**: it reads what the operator already
collected through the project's compliance-gated workflow and
normalizes it.  It is therefore a manual source (``bulk_extraction
_allowed = False``): it can only be used through the import workflow,
never by an automatic discovery run.

Permission basis: ``user_provided_export`` - the operator's own
authorized session.

The same records can also be imported from a CSV export of the store,
which is useful when the operator wants to review the data before it
enters the lead database.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RawContactRecord,
    SourceCapabilities,
    SourceRestrictedError,
    utcnow,
)
from apps.leadgen.sources.csv_import import parse_csv_text


#: Where the operator's candidate store lives by default.
DEFAULT_STORE_PATH = Path("data/jobagent.db")

#: The table the people workflow writes to.
DEFAULT_TABLE = "linkedin_people_candidates"

#: Columns the adapter reads.
STORE_COLUMNS = (
    "profile_url",
    "name",
    "title",
    "category",
    "score",
    "reason",
    "confidence",
    "company",
    "company_url",
    "source_page",
    "discovered_at",
    "classified_at",
    "status",
    "exclusion_reason",
    "metadata_json",
)


def _timestamp(value) -> datetime:
    """Convert a store epoch timestamp into an aware datetime."""
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return utcnow()
    if seconds <= 0:
        return utcnow()
    try:
        return datetime.fromtimestamp(seconds, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):  # pragma: no cover - defensive
        return utcnow()


def read_store_rows(
    store_path: str | Path | None = None,
    *,
    table: str = DEFAULT_TABLE,
) -> list[dict]:
    """Read the candidate rows of the operator's store.

    A missing store or table is an error with an explanatory message -
    never an empty result that would look like a successful import.
    """
    path = Path(store_path or DEFAULT_STORE_PATH)
    if not path.exists():
        raise FileNotFoundError(
            f"the operator's people store was not found at {path}; "
            "run the project's people workflow first, or import a CSV export "
            "with --file"
        )
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (table,)
        )
        if cursor.fetchone() is None:
            raise FileNotFoundError(
                f"the table '{table}' does not exist in {path}; "
                "run the project's people workflow first, or import a CSV export "
                "with --file"
            )
        columns = ", ".join(STORE_COLUMNS)
        cursor.execute(f"SELECT {columns} FROM {table}")
        names = [description[0] for description in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]
    finally:
        connection.close()


def rows_to_records(rows: list[dict], *, source_name: str) -> list[RawContactRecord]:
    """Normalize store rows into canonical contact records."""
    records: list[RawContactRecord] = []
    for row in rows:
        profile_url = str(row.get("profile_url") or "").strip()
        name = str(row.get("name") or "").strip()
        title = str(row.get("title") or "").strip()
        if not name:
            # A record without an identity is not a contact.
            continue
        company = str(row.get("company") or "").strip()
        observed = _timestamp(row.get("classified_at")) if row.get("classified_at") else (
            _timestamp(row.get("discovered_at")) if row.get("discovered_at") else utcnow()
        )
        record_id = profile_url or f"{company}:{name}:{title}"
        records.append(
            RawContactRecord(
                source_name=source_name,
                source_record_id=record_id,
                full_name=name,
                current_job_title=title,
                profile_url=profile_url,
                # The store keeps the company's LinkedIn slug.  It is used
                # as the employer name; the LinkedIn company URL is kept
                # separately so no domain is invented.
                current_company_name=company,
                company_linkedin_url=str(row.get("company_url") or "").strip(),
                permission_basis="user_provided_export",
                source_url=str(row.get("source_page") or "").strip(),
                observed_at=observed,
                raw={key: value for key, value in row.items() if value not in (None, "")},
            )
        )
    return records


class OperatorStoreAdapter(ContactSourceAdapter):
    """Import the records the operator already collected."""

    name = "operator_store"
    type = "operator_store"
    dialect = "plain"
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=False,
        manual_import_required=True,
        supports_pagination=False,
        requires_credentials=False,
        notes=(
            "Records the operator already collected with their own authorized "
            "session (the project's people store). Manual import only."
        ),
    )

    @property
    def store_path(self) -> str:
        return str(self.source_config.get("store_path") or DEFAULT_STORE_PATH)

    @property
    def table(self) -> str:
        return str(self.source_config.get("table") or DEFAULT_TABLE)

    def fetch(self, query, *, dry_run: bool = False) -> FetchResult:
        """Automatic execution is not permitted for a manual source."""
        raise SourceRestrictedError(
            "operator_store is a manual source: use "
            "`manage.py import_contacts --source operator_store`"
        )

    def import_file(
        self,
        path: str | Path | None = None,
        *,
        column_map: dict | None = None,
        permission_basis: str | None = None,
    ) -> FetchResult:
        """Import the operator's store (or a CSV export of it)."""
        if path:
            file_path = Path(path)
            if not file_path.exists():
                raise FileNotFoundError(f"import file not found: {file_path}")
            text = file_path.read_text(encoding="utf-8-sig", errors="replace")
            result = parse_csv_text(
                text,
                source_name=self.name,
                permission_basis=permission_basis or self.permission_basis,
                column_map=column_map or self.source_config.get("column_map"),
                source_url=str(file_path),
            )
            return result

        rows = read_store_rows(self.store_path, table=self.table)
        records = rows_to_records(rows, source_name=self.name)
        result = FetchResult(records=records, pages_fetched=1)
        skipped = len(rows) - len(records)
        if skipped:
            result.errors.append(
                f"{skipped} store row(s) had no person name and were skipped"
            )
        result.checkpoint = {
            "store_path": self.store_path,
            "table": self.table,
            "rows_read": len(rows),
            "records_imported": len(records),
        }
        return result

    def export_to_csv(self, target: str | Path) -> tuple[Path, int]:
        """Write the store as a CSV (for operator review before import)."""
        rows = read_store_rows(self.store_path, table=self.table)
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(STORE_COLUMNS))
            writer.writeheader()
            for row in rows:
                writer.writerow({key: row.get(key, "") for key in STORE_COLUMNS})
        return path, len(rows)

    def read_text(self) -> str:
        """Return the store as CSV text (used by the import workflow)."""
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(STORE_COLUMNS))
        writer.writeheader()
        for row in read_store_rows(self.store_path, table=self.table):
            writer.writerow({key: row.get(key, "") for key in STORE_COLUMNS})
        return buffer.getvalue()
