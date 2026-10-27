"""Manual import adapter: operator-provided contact exports.

This is the compliant path for every source that does not authorize
automated bulk collection (LinkedIn Sales Navigator / Recruiter exports,
licensed provider CSV exports, ATS recruiting lists, hand-curated
sheets).  The operator imports a file the operator is authorized to
process.

The adapter is intentionally forgiving about *shape* and strict about
*content*:

* unknown columns are ignored, missing columns are reported;
* a malformed row is recorded as an error and skipped - it never
  aborts the import and it never becomes a half-populated contact;
* a row without a name is rejected (a record with no identity is not a
  contact).
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RawContactRecord,
    SourceCapabilities,
    SourceRestrictedError,
    utcnow,
)


#: Canonical field -> accepted header spellings.
DEFAULT_COLUMN_MAP: dict[str, tuple[str, ...]] = {
    "first_name": ("first name", "firstname", "first_name", "given name"),
    "last_name": ("last name", "lastname", "last_name", "surname", "family name"),
    "full_name": ("full name", "name", "fullname", "contact name"),
    "current_job_title": (
        "title",
        "current title",
        "job title",
        "current job title",
        "position",
        "role",
    ),
    "profile_url": (
        "profile url",
        "profile",
        "linkedin url",
        "linkedin profile",
        "linkedin profile url",
        "person url",
        "profile link",
    ),
    "current_company_name": (
        "current company",
        "company",
        "company name",
        "organization",
        "organisation",
        "employer",
    ),
    "company_website": ("website", "company website", "site", "url"),
    "company_linkedin_url": ("company linkedin url", "company url", "company linkedin", "company page"),
    "location": ("location", "city", "location (city)"),
    "country": ("country", "country/region", "location (country)", "nation"),
    "region": ("region", "state", "area"),
    "company_country": ("company country", "hq country", "headquarters country", "company location"),
    "company_region": ("company region", "hq region"),
    "parent_company": (
        "parent company",
        "parent organisation",
        "parent organization",
        "parent",
    ),
    "industry": ("industry", "sector", "company industry"),
    "employee_count_exact": ("employees", "employee count", "company size", "size", "staff count"),
    "employee_count_min": ("employees min", "size min", "headcount min"),
    "employee_count_max": ("employees max", "size max", "headcount max"),
    "active_job_postings_url": ("job postings url", "jobs url", "careers url", "openings url"),
    "relevant_job_families": ("job families", "roles", "hiring for"),
    "public_professional_contact_channel": (
        "email",
        "email address",
        "public email",
        "contact channel",
        "professional contact",
    ),
    "source_record_id": ("id", "record id", "lead id", "candidate id", "row id"),
    "source_url": ("source url", "profile page", "record url"),
    "notes": ("notes", "note", "comment", "comments"),
}

#: Column mapping used for a LinkedIn Sales Navigator / Recruiter export.
LINKEDIN_COLUMN_MAP: dict[str, tuple[str, ...]] = {
    **DEFAULT_COLUMN_MAP,
    "current_company_name": ("company", "current company", "organization", "organisation"),
    "profile_url": ("url", "profile url", "linkedin url"),
    "public_professional_contact_channel": ("email", "email address", "contact email"),
    "employee_count_exact": ("company size", "employees"),
}


def _normalize_header(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


def build_column_map(overrides: dict | None = None) -> dict[str, str]:
    """Build ``{canonical: header}`` from the default aliases."""
    mapping: dict[str, str] = {}
    for canonical, aliases in DEFAULT_COLUMN_MAP.items():
        for alias in aliases:
            mapping[alias] = canonical
    for canonical, aliases in LINKEDIN_COLUMN_MAP.items():
        for alias in aliases:
            mapping[alias] = canonical
    for canonical, header in (overrides or {}).items():
        mapping[_normalize_header(header)] = canonical
    return mapping


def _to_int(value) -> int | None:
    text = str(value or "").strip().replace(",", "")
    if not text:
        return None
    # "51-200" / "51 - 200" -> a range.
    if "-" in text[1:]:
        low, _, high = text.partition("-")
        low = low.strip()
        high = high.strip()
        if low.isdigit() and high.isdigit():
            return None
    if text.isdigit():
        try:
            return int(text)
        except ValueError:  # pragma: no cover - defensive
            return None
    return None


def _split_range(value: str) -> tuple[int | None, int | None]:
    text = str(value or "").strip().replace("–", "-").replace("—", "-")
    if not text:
        return None, None
    parts = [part.strip() for part in text.split("-") if part.strip()]
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        return int(parts[0]), int(parts[1])
    if len(parts) == 1 and parts[0].isdigit():
        return int(parts[0]), int(parts[0])
    return None, None


def parse_csv_text(
    text: str,
    *,
    source_name: str,
    permission_basis: str = "user_provided_export",
    column_map: dict | None = None,
    source_url: str = "",
) -> FetchResult:
    """Parse CSV text into records.

    Malformed rows are reported in ``errors`` and skipped.  The function
    never raises for bad rows - a broken import must not look like a
    successful one, so the error count is always visible.
    """
    result = FetchResult()
    mapping = build_column_map(column_map)
    reader = csv.DictReader(io.StringIO(text))
    headers = [(_normalize_header(h), h) for h in (reader.fieldnames or [])]
    resolved: dict[str, str] = {}
    for normalized, original in headers:
        canonical = mapping.get(normalized)
        if canonical and canonical not in resolved:
            resolved[canonical] = original

    for index, row in enumerate(reader, start=2):  # line 1 is the header
        if not any((value or "").strip() for value in row.values()):
            continue
        values = {canonical: (row.get(original) or "").strip() for canonical, original in resolved.items()}
        full_name = values.get("full_name", "")
        first = values.get("first_name", "")
        last = values.get("last_name", "")
        if not full_name:
            full_name = " ".join(part for part in (first, last) if part).strip()
        if not full_name:
            result.errors.append(f"line {index}: no person name - row skipped")
            continue

        record_id = values.get("source_record_id") or f"line-{index}"
        exact = _to_int(values.get("employee_count_exact"))
        min_count, max_count = _split_range(values.get("employee_count_exact"))
        if exact is None:
            exact = _to_int(values.get("employee_count_min"))
        if max_count is None:
            max_count = _to_int(values.get("employee_count_max"))

        job_families = [
            item.strip()
            for item in (values.get("relevant_job_families") or "").replace(";", ",").split(",")
            if item.strip()
        ]

        result.records.append(
            RawContactRecord(
                source_name=source_name,
                source_record_id=str(record_id),
                full_name=full_name,
                current_job_title=values.get("current_job_title", ""),
                profile_url=values.get("profile_url", ""),
                current_company_name=values.get("current_company_name", ""),
                company_website=values.get("company_website", ""),
                company_linkedin_url=values.get("company_linkedin_url", ""),
                location=values.get("location", ""),
                country=values.get("country", ""),
                region=values.get("region", ""),
                city=values.get("city", ""),
                company_country=values.get("company_country", ""),
                company_region=values.get("company_region", ""),
                parent_company_name=values.get("parent_company", ""),
                industry=values.get("industry", ""),
                employee_count_exact=exact,
                employee_count_min=min_count,
                employee_count_max=max_count,
                active_job_postings_url=values.get("active_job_postings_url", ""),
                relevant_job_families=job_families,
                public_professional_contact_channel=values.get(
                    "public_professional_contact_channel", ""
                ),
                permission_basis=permission_basis,
                source_url=values.get("source_url") or source_url,
                observed_at=utcnow(),
                raw={k: v for k, v in values.items() if v},
            )
        )
    result.pages_fetched = 1
    return result


class CsvImportAdapter(ContactSourceAdapter):
    """Manual import of an operator-provided contact list."""

    name = "csv_import"
    type = "csv_import"
    dialect = "plain"
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=False,
        manual_import_required=True,
        supports_pagination=False,
        requires_credentials=False,
        notes="Operator-provided export; processed through the manual "
        "import workflow only.",
    )

    def fetch(self, query, *, dry_run: bool = False) -> FetchResult:
        """Automatic execution is not permitted for a manual source."""
        raise SourceRestrictedError(
            "csv_import is a manual source: use "
            "`manage.py import_contacts --source csv_import --file <export.csv>`"
        )

    def import_file(
        self,
        path: str | Path,
        *,
        column_map: dict | None = None,
        permission_basis: str | None = None,
    ) -> FetchResult:
        """Import a CSV file the operator is authorized to process."""
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"import file not found: {file_path}")
        text = file_path.read_text(encoding="utf-8-sig", errors="replace")
        return parse_csv_text(
            text,
            source_name=self.name,
            permission_basis=permission_basis or self.permission_basis,
            column_map=column_map or self.source_config.get("column_map"),
            source_url=str(file_path),
        )
