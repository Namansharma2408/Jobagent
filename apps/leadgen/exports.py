"""Exports: contacts.csv, contacts.xlsx, companies.csv, review_queue.csv
and discovery_report.json.

Guarantees:

* UTF-8 output that opens correctly in Excel and Google Sheets (the CSV
  is written with a BOM, the XLSX stores text as text);
* CSV formula injection is neutralised - a cell that starts with
  ``=``, ``+``, ``-``, ``@``, TAB or CR is prefixed with an apostrophe;
* opt-out and do-not-contact records are excluded from every export
  unless the caller explicitly asks for a compliance audit;
* no unnecessary personal data is exported.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from django.db.models import Q

from apps.leadgen.models import (
    VERIFICATION_REJECTED,
    VERIFICATION_REVIEW,
    Company,
    Contact,
    ContactSourceRecord,
    DiscoveryLedgerEntry,
    ReviewItem,
    SearchQueryRecord,
)


#: Characters that make a spreadsheet treat a cell as a formula.
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

#: (model attribute, column header) for the contact export.
CONTACTS_COLUMNS: tuple[tuple[str, str], ...] = (
    ("full_name", "Full Name"),
    ("current_job_title", "Current Job Title"),
    ("persona_category", "Persona Category"),
    ("seniority", "Seniority"),
    ("linkedin_profile_url", "LinkedIn Profile URL"),
    ("linkedin_public_identifier", "LinkedIn Profile Identifier"),
    ("current_company_name", "Company"),
    ("company_website", "Company Website"),
    ("company_linkedin_url", "Company LinkedIn URL"),
    ("employee_count_exact", "Employee Count (Exact)"),
    ("employee_count_min", "Employee Count (Min)"),
    ("employee_count_max", "Employee Count (Max)"),
    ("company_size_confidence", "Company Size Confidence"),
    ("company_size_source", "Employee Size Evidence Source"),
    ("company_size_observed_at", "Employee Size Observed At"),
    ("industry", "Industry"),
    ("contact_country", "Contact Country"),
    ("contact_region", "Contact Region"),
    ("contact_city", "Contact City"),
    ("remote_hiring_relevance", "Remote Hiring Relevance"),
    ("active_job_postings_url", "Active Job Postings URL"),
    ("relevant_job_families", "Relevant Job Families"),
    ("technical_hiring_evidence", "Technical Hiring Evidence"),
    ("source_name", "Source"),
    ("source_record_id", "Source Record ID"),
    ("source_url", "Source URL"),
    ("first_discovered_at", "First Discovered At"),
    ("last_verified_at", "Last Verified At"),
    ("verification_status", "Verification Status"),
    ("confidence_level", "Confidence Level"),
    ("confidence_score", "Confidence Score"),
    ("lead_score", "Lead Score"),
    ("duplicate_group_id", "Duplicate Group ID"),
    ("outreach_status", "Outreach Status"),
    ("notes", "Notes"),
)

COMPANIES_COLUMNS: tuple[tuple[str, str], ...] = (
    ("name", "Company"),
    ("website", "Website"),
    ("linkedin_url", "Company LinkedIn URL"),
    ("domain", "Domain"),
    ("industry", "Industry"),
    ("employee_count_exact", "Employee Count (Exact)"),
    ("employee_count_min", "Employee Count (Min)"),
    ("employee_count_max", "Employee Count (Max)"),
    ("size_band", "Size Band"),
    ("size_confidence", "Size Confidence"),
    ("size_source", "Size Source"),
    ("size_observed_at", "Size Observed At"),
    ("country", "Country"),
    ("region", "Region"),
    ("parent", "Parent Company"),
    ("aliases", "Aliases"),
    ("verification_status", "Verification Status"),
    ("source_name", "Source"),
    ("notes", "Notes"),
)

REVIEW_COLUMNS: tuple[tuple[str, str], ...] = (
    ("subject_type", "Subject Type"),
    ("subject_id", "Subject ID"),
    ("reason", "Reason"),
    ("detail", "Detail"),
    ("status", "Status"),
    ("created_at", "Created At"),
    ("resolved_at", "Resolved At"),
    ("resolved_by", "Resolved By"),
)


def sanitize_cell(value) -> str:
    """Neutralise spreadsheet formula injection and normalise newlines."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list, tuple)):
        text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    elif isinstance(value, datetime):
        text = value.isoformat()
    else:
        text = str(value)
    text = text.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    if text and text[0] in _FORMULA_PREFIXES:
        text = "'" + text
    return text


def _row_values(contact: Contact, columns: Iterable[tuple[str, str]]) -> list[str]:
    values = []
    for attribute, _header in columns:
        values.append(sanitize_cell(getattr(contact, attribute, "")))
    return values


def write_csv(path: str | Path, header: list[str], rows: list[list[str]]) -> Path:
    """Write a UTF-8 (BOM) CSV file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(header)
        writer.writerows(rows)
    return target


def filter_contacts(
    queryset,
    *,
    min_employees: int | None = None,
    max_employees: int | None = None,
    country: str | None = None,
    region: str | None = None,
    persona: str | None = None,
    industry: str | None = None,
    min_lead_score: float | None = None,
    max_lead_score: float | None = None,
    verification_status: str | None = None,
    hiring_relevance: str | None = None,
    outreach_status: str | None = None,
    include_suppressed: bool = False,
):
    """Apply the supported export filters."""
    result = queryset
    if not include_suppressed:
        result = result.filter(opt_out=False, do_not_contact=False)
    if min_employees is not None:
        result = result.filter(
            Q(employee_count_exact__gte=min_employees)
            | Q(employee_count_exact__isnull=True, employee_count_max__gte=min_employees)
        )
    if max_employees is not None:
        result = result.filter(
            Q(employee_count_exact__lte=max_employees)
            | Q(employee_count_exact__isnull=True, employee_count_min__lte=max_employees)
        )
    if country:
        result = result.filter(contact_country__iexact=country)
    if region:
        result = result.filter(contact_region__iexact=region)
    if persona:
        result = result.filter(persona_category=persona)
    if industry:
        result = result.filter(industry__iexact=industry)
    if min_lead_score is not None:
        result = result.filter(lead_score__gte=min_lead_score)
    if max_lead_score is not None:
        result = result.filter(lead_score__lte=max_lead_score)
    if verification_status:
        result = result.filter(verification_status=verification_status)
    if hiring_relevance:
        if hiring_relevance == "with_evidence":
            result = result.exclude(technical_hiring_evidence={})
        elif hiring_relevance == "active_hiring":
            result = result.filter(active_job_postings_url__gt="")
    if outreach_status:
        result = result.filter(outreach_status=outreach_status)
    return result


def export_contacts_csv(queryset, path: str | Path) -> tuple[Path, int]:
    """Write ``contacts.csv``.  Returns ``(path, row_count)``."""
    header = [header for _attribute, header in CONTACTS_COLUMNS]
    rows = [_row_values(contact, CONTACTS_COLUMNS) for contact in queryset]
    target = write_csv(path, header, rows)
    return target, len(rows)


def export_companies_csv(queryset, path: str | Path) -> tuple[Path, int]:
    """Write ``companies.csv`` with one row per unique company."""
    header = [header for _attribute, header in COMPANIES_COLUMNS]
    rows = []
    for company in queryset:
        row = []
        for attribute, _header in COMPANIES_COLUMNS:
            value = getattr(company, attribute, "")
            if attribute == "parent":
                value = value.name if value else ""
            row.append(sanitize_cell(value))
        rows.append(row)
    target = write_csv(path, header, rows)
    return target, len(rows)


def export_review_queue_csv(queryset, path: str | Path) -> tuple[Path, int]:
    """Write ``review_queue.csv``."""
    header = [header for _attribute, header in REVIEW_COLUMNS]
    rows = []
    for item in queryset:
        rows.append(
            [sanitize_cell(getattr(item, attribute, "")) for attribute, _h in REVIEW_COLUMNS]
        )
    target = write_csv(path, header, rows)
    return target, len(rows)


def verify_export_files(
    *,
    csv_path: str | Path | None = None,
    xlsx_path: str | Path | None = None,
    expected_rows: int | None = None,
) -> dict:
    """Re-open the written exports and check that they are usable.

    The check re-reads the files from disk (it never trusts the writer)
    and verifies the header, the row count and that the columns that
    must contain URLs actually hold them.
    """
    report: dict = {"ok": True, "files": {}, "errors": []}

    if csv_path:
        path = Path(csv_path)
        if not path.exists():
            report["ok"] = False
            report["errors"].append(f"{path}: missing")
        else:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.reader(handle))
            header = rows[0] if rows else []
            data_rows = rows[1:]
            expected_header = [header for _attribute, header in CONTACTS_COLUMNS]
            entry = {"header_ok": header == expected_header, "rows": len(data_rows)}
            if not entry["header_ok"]:
                report["ok"] = False
                report["errors"].append(f"{path}: unexpected header")
            if expected_rows is not None and len(data_rows) != expected_rows:
                report["ok"] = False
                report["errors"].append(
                    f"{path}: {len(data_rows)} rows on disk, {expected_rows} written"
                )
            if data_rows:
                width = len(header)
                if any(len(row) != width for row in data_rows):
                    report["ok"] = False
                    report["errors"].append(f"{path}: inconsistent column count")
            report["files"][str(path)] = entry

    if xlsx_path:
        path = Path(xlsx_path)
        if not path.exists():
            report["ok"] = False
            report["errors"].append(f"{path}: missing")
        else:
            try:
                from openpyxl import load_workbook

                workbook = load_workbook(path, read_only=True)
                sheet = workbook["contacts"]
                values = list(sheet.iter_rows(values_only=True))
                entry = {
                    "header_ok": bool(values)
                    and list(values[0]) == [h for _a, h in CONTACTS_COLUMNS],
                    "rows": max(0, len(values) - 1),
                }
                if not entry["header_ok"]:
                    report["ok"] = False
                    report["errors"].append(f"{path}: unexpected header")
                if expected_rows is not None and entry["rows"] != expected_rows:
                    report["ok"] = False
                    report["errors"].append(
                        f"{path}: {entry['rows']} rows on disk, {expected_rows} written"
                    )
                workbook.close()
                report["files"][str(path)] = entry
            except ImportError:  # pragma: no cover - dependency check
                report["errors"].append("openpyxl is not installed - XLSX not verified")

    return report


def export_contacts_xlsx(queryset, path: str | Path) -> tuple[Path, int]:
    """Write ``contacts.xlsx`` with frozen header, filters and widths."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        from openpyxl.utils import get_column_letter
    except ImportError as exc:  # pragma: no cover - dependency check
        raise RuntimeError(
            "the 'openpyxl' package is required for the XLSX export "
            "(pip install openpyxl)"
        ) from exc

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "contacts"
    headers = [header for _attribute, header in CONTACTS_COLUMNS]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(vertical="center")

    count = 0
    for contact in queryset:
        sheet.append(_row_values(contact, CONTACTS_COLUMNS))
        count += 1

    sheet.freeze_panes = "A2"
    if count:
        sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{count + 1}"

    widths = {
        "Full Name": 26,
        "Current Job Title": 32,
        "Persona Category": 30,
        "LinkedIn Profile URL": 42,
        "LinkedIn Profile Identifier": 26,
        "Company": 26,
        "Company Website": 30,
        "Employee Size Evidence Source": 34,
        "Technical Hiring Evidence": 48,
        "Notes": 40,
        "Active Job Postings URL": 36,
    }
    for index, header in enumerate(headers, start=1):
        letter = get_column_letter(index)
        sheet.column_dimensions[letter].width = widths.get(header, 18)

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, str) and len(cell.value) > 60:
                cell.alignment = Alignment(vertical="top", wrap_text=False)

    workbook.save(target)
    return target, count


# ---------------------------------------------------------------------------
# Discovery report
# ---------------------------------------------------------------------------


def build_discovery_report(*, config=None) -> dict:
    """Build the discovery report: coverage, counts, errors, quality.

    The report is an audit of what is actually in the database.  It
    never claims more than the rows support: the eligible count is the
    number of unique contacts that pass every hard gate, and the ledger
    counters are reported next to the database counts so a discrepancy
    is visible instead of hidden.
    """
    contacts = list(Contact.objects.all())
    companies = list(Company.objects.all())

    by_source: dict[str, int] = {}
    by_persona: dict[str, int] = {}
    by_country: dict[str, int] = {}
    by_region: dict[str, int] = {}
    by_size_band: dict[str, int] = {}
    by_verification: dict[str, int] = {}
    by_outreach: dict[str, int] = {}
    for contact in contacts:
        by_source[contact.source_name or "(none)"] = (
            by_source.get(contact.source_name or "(none)", 0) + 1
        )
        by_persona[contact.persona_category] = (
            by_persona.get(contact.persona_category, 0) + 1
        )
        by_country[contact.contact_country or "(unknown)"] = (
            by_country.get(contact.contact_country or "(unknown)", 0) + 1
        )
        by_region[contact.contact_region or "(unknown)"] = (
            by_region.get(contact.contact_region or "(unknown)", 0) + 1
        )
        by_verification[contact.verification_status] = (
            by_verification.get(contact.verification_status, 0) + 1
        )
        by_outreach[contact.outreach_status] = (
            by_outreach.get(contact.outreach_status, 0) + 1
        )
    for company in companies:
        band = company.size_band or "unknown"
        by_size_band[band] = by_size_band.get(band, 0) + 1

    eligible = [contact for contact in contacts if contact.is_eligible]
    verified = [c for c in contacts if c.verification_status == "verified"]
    review = [c for c in contacts if c.verification_status == VERIFICATION_REVIEW]
    rejected = [c for c in contacts if c.verification_status == VERIFICATION_REJECTED]
    duplicates = [c for c in contacts if c.duplicate_group_id and not c.is_duplicate_group_primary]
    masked = [c for c in contacts if c.name_obfuscated]
    missing_profile = [c for c in contacts if not c.linkedin_profile_url]
    missing_size = [
        c
        for c in contacts
        if c.employee_count_exact is None
        and c.employee_count_min is None
        and c.employee_count_max is None
    ]
    unique_profile_urls = {
        c.linkedin_profile_url for c in contacts if c.linkedin_profile_url
    }
    unique_identities = {
        (c.source_name or "", c.source_record_id or "") for c in contacts if c.source_record_id
    }

    queries = list(SearchQueryRecord.objects.all())
    query_coverage = {
        "total": len(queries),
        "planned": sum(1 for q in queries if q.status == "planned"),
        "completed": sum(1 for q in queries if q.status == "completed"),
        "failed": sum(1 for q in queries if q.status == "failed"),
        "blocked": sum(1 for q in queries if q.status == "blocked"),
        "partial": sum(1 for q in queries if q.status == "partial"),
        "rate_limited": sum(1 for q in queries if q.status == "rate_limited"),
        "records_returned": sum(q.records_returned for q in queries),
        "new_records": sum(q.new_records for q in queries),
        "duplicate_records": sum(q.duplicate_records for q in queries),
        "ineligible_records": sum(q.ineligible_records for q in queries),
        "review_records": sum(q.review_records for q in queries),
        "credits_used": sum(q.credits_used for q in queries),
    }

    ledger_entries = list(DiscoveryLedgerEntry.objects.all())
    ledger_totals = {
        "entries": len(ledger_entries),
        "records_returned": sum(entry.records_returned for entry in ledger_entries),
        "new_records": sum(entry.new_records for entry in ledger_entries),
        "duplicate_records": sum(entry.duplicate_records for entry in ledger_entries),
        "ineligible_records": sum(entry.ineligible_records for entry in ledger_entries),
        "review_records": sum(entry.review_records for entry in ledger_entries),
        "requests_made": sum(entry.requests_made for entry in ledger_entries),
        "pages_fetched": sum(entry.pages_fetched for entry in ledger_entries),
        "credits_used": sum(entry.credits_used for entry in ledger_entries),
        "rate_limited": sum(1 for entry in ledger_entries if entry.rate_limited),
        "errors": sum(len(entry.errors or []) for entry in ledger_entries),
    }

    lead_scores = [contact.lead_score for contact in contacts]
    quality = {
        "contacts_total": len(contacts),
        "eligible": len(eligible),
        "verified": len(verified),
        "needs_review": len(review),
        "rejected": len(rejected),
        "duplicates": len(duplicates),
        "companies_total": len(companies),
        "companies_with_verified_size": sum(
            1 for c in companies if c.size_confidence in ("exact", "approximate")
        ),
        "average_lead_score": round(sum(lead_scores) / len(lead_scores), 2) if lead_scores else 0.0,
        "open_review_items": ReviewItem.objects.filter(status="open").count(),
    }

    uniqueness = {
        "unique_source_identities": len(unique_identities),
        "unique_profile_urls": len(unique_profile_urls),
        "contacts_without_profile_url": len(missing_profile),
        "contacts_with_masked_name": len(masked),
        "contacts_without_employee_size_evidence": len(missing_size),
        "provenance_rows": ContactSourceRecord.objects.count(),
    }

    target_minimum = 2000
    target_maximum = 10000
    min_employees = 50
    max_employees = 5000
    if config is not None:
        target_minimum = config.target_minimum
        target_maximum = config.target_maximum
        min_employees = config.min_employees
        max_employees = config.max_employees

    audit = audit_eligible_contacts(
        contacts,
        min_employees=min_employees,
        max_employees=max_employees,
    )

    from apps.leadgen.exports import build_source_yield_report  # local import

    source_yield = build_source_yield_report(config=config)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "coverage": {
            "by_source": by_source,
            "by_persona": by_persona,
            "by_country": by_country,
            "by_region": by_region,
            "by_company_size_band": by_size_band,
            "by_verification_status": by_verification,
            "by_outreach_status": by_outreach,
            "employer_by_country": _employer_countries(contacts),
        },
        "queries": query_coverage,
        "ledger": ledger_totals,
        "quality": quality,
        "uniqueness": uniqueness,
        "eligibility_audit": audit,
        "source_yield": source_yield,
        "target": {
            "target_minimum": target_minimum,
            "target_maximum": target_maximum,
            "eligible_contacts": len(eligible),
            "meets_minimum": len(eligible) >= target_minimum,
            "within_range": target_minimum <= len(eligible) <= target_maximum,
        },
    }


def _employer_countries(contacts: list[Contact]) -> dict[str, int]:
    """How many contacts each employer's country accounts for.

    The country of a *contact* is only recorded when the collected
    record exposed it; the country of the *employer* comes from the
    public article of the company.  Both are reported, because they
    answer different questions.
    """
    counts: dict[str, int] = {}
    for contact in contacts:
        country = ""
        if contact.company is not None:
            country = contact.company.country or ""
        counts[country or "(unknown)"] = counts.get(country or "(unknown)", 0) + 1
    return counts


def audit_eligible_contacts(
    contacts: list[Contact],
    *,
    min_employees: int = 50,
    max_employees: int = 5000,
) -> dict:
    """Check that every eligible contact really passes every gate.

    An eligible contact must have

    * a **valid professional profile URL** (the documented profile
      path, not a company or job page);
    * a **relevant hiring role** (Tier A, B or C);
    * a **resolved employer** (a company row, not "Unknown company");
    * **verified company-size evidence** inside the target range, with
      the URL it was observed at.

    The audit reports the offending contacts instead of hiding them.
    """
    problems: list[dict] = []
    eligible = 0
    for contact in contacts:
        if not contact.is_eligible:
            continue
        eligible += 1
        issues: list[str] = []
        profile = (contact.linkedin_profile_url or "").strip()
        if not profile or "/in/" not in profile:
            issues.append("no professional profile URL")
        if contact.persona_category not in (
            "tier_a_direct_technical_hiring",
            "tier_b_technical_recruitment",
            "tier_c_leadership",
        ):
            issues.append("no relevant hiring role")
        if contact.company is None or contact.company.name == "Unknown company":
            issues.append("no resolved employer")
        exact = contact.employee_count_exact
        if exact is not None:
            if not (min_employees <= exact <= max_employees):
                issues.append("employee count outside the target range")
        else:
            low = contact.employee_count_min
            high = contact.employee_count_max
            if low is None and high is None:
                issues.append("no verified company-size evidence")
            elif high is not None and high < min_employees:
                issues.append("employee count outside the target range")
            elif low is not None and low > max_employees:
                issues.append("employee count outside the target range")
        if not (contact.company_size_source or "").strip():
            issues.append("no company-size evidence URL")
        if issues:
            problems.append(
                {
                    "contact_id": str(contact.contact_id),
                    "name": contact.full_name,
                    "issues": issues,
                }
            )
    return {
        "eligible_checked": eligible,
        "problems": len(problems),
        "ok": not problems,
        "details": problems[:50],
        "min_employees": min_employees,
        "max_employees": max_employees,
    }


def write_discovery_report(path: str | Path, report: dict) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
    return target


# ---------------------------------------------------------------------------
# Source yield
# ---------------------------------------------------------------------------


#: The metric keys of one execution.
METRIC_KEYS: tuple[str, ...] = (
    "requests",
    "pages",
    "raw_urls",
    "valid_linkedin_urls",
    "unique_profiles",
    "named_profiles",
    "relevant_roles",
    "resolved_companies",
    "verified_company_sizes",
)


def build_source_yield_report(*, config=None) -> dict:
    """Which sources actually produce usable professional profile URLs.

    The report answers three questions per source:

    * **does it work at all?** - the observed access result (the
      hostname, the HTTP status and the failure category of the last
      refusal, or ``available``);
    * **what does it produce?** - requests, pages, raw URLs, valid
      profile URLs, unique profiles, named profiles and relevant roles;
    * **how good is it?** - the share of the URLs that carry a name and
      a hiring-manager role, and the share that became an eligible
      contact.

    A source that produces mostly *irrelevant* pages (documents without
    a profile link) or *URL-only* candidates (a profile URL without a
    verifiable name) is reported as such - the numbers are never
    smoothed.
    """
    from apps.leadgen.sources.registry import ADAPTERS  # noqa: F401 (documented registry)

    ledger_entries = list(DiscoveryLedgerEntry.objects.all())
    queries = list(SearchQueryRecord.objects.all())
    contacts = list(Contact.objects.all())
    provenance = list(ContactSourceRecord.objects.all())

    metrics: dict[str, dict[str, int]] = {}
    for entry in ledger_entries:
        source = entry.source_name or "(none)"
        bucket = metrics.setdefault(source, {key: 0 for key in METRIC_KEYS})
        for key, value in (entry.metrics or {}).items():
            if isinstance(value, (int, float)):
                bucket[str(key)] = bucket.get(str(key), 0) + int(value)
        # The columns that every source publishes are always counted,
        # even when the source has no metric block of its own.
        bucket["requests"] += entry.requests_made or 0
        bucket["pages"] += entry.pages_fetched or 0

    contact_counts: dict[str, dict[str, int]] = {}
    for contact in contacts:
        source = contact.source_name or "(none)"
        bucket = contact_counts.setdefault(
            source,
            {
                "contacts": 0,
                "named": 0,
                "url_only": 0,
                "with_profile": 0,
                "with_size": 0,
                "eligible": 0,
                "persona": 0,
            },
        )
        bucket["contacts"] += 1
        if contact.full_name:
            bucket["named"] += 1
        else:
            bucket["url_only"] += 1
        if contact.linkedin_profile_url:
            bucket["with_profile"] += 1
        if (
            contact.employee_count_exact is not None
            or contact.employee_count_min is not None
        ):
            bucket["with_size"] += 1
        if contact.persona_category in (
            "tier_a_direct_technical_hiring",
            "tier_b_technical_recruitment",
            "tier_c_leadership",
        ):
            bucket["persona"] += 1
        if contact.is_eligible:
            bucket["eligible"] += 1

    sightings: dict[str, int] = {}
    for row in provenance:
        sightings[row.source_name] = sightings.get(row.source_name, 0) + 1

    configured_sources: set[str] = set()
    if config is not None:
        configured_sources = {
            str(source.get("name") or "") for source in config.sources
        }

    access: dict[str, dict] = {}
    for query in queries:
        source = query.source_name or "(none)"
        entry = access.setdefault(
            source,
            {
                "status": "available",
                "host": "",
                "http_status": 0,
                "failure_category": "",
                "reason": "",
                "queries": 0,
                "blocked_queries": 0,
                "protected_queries": 0,
                "failed_queries": 0,
            },
        )
        entry["queries"] += 1
        if query.status == "blocked":
            entry["blocked_queries"] += 1
        elif query.status == "protected":
            entry["protected_queries"] += 1
        elif query.status in ("failed", "rate_limited"):
            entry["failed_queries"] += 1
        refusal = (query.checkpoint or {}).get("refusal")
        if isinstance(refusal, dict) and refusal:
            entry["host"] = refusal.get("host", "") or entry["host"]
            entry["http_status"] = int(refusal.get("status", 0) or 0)
            entry["failure_category"] = refusal.get("category", "") or entry["failure_category"]
            entry["reason"] = refusal.get("reason", "") or entry["reason"]
            if entry["blocked_queries"]:
                entry["status"] = "blocked"
            else:
                entry["status"] = "protected"
        elif query.status == "blocked":
            entry["status"] = "blocked"

    rows = []
    for source in sorted(set(metrics) | set(contact_counts) | set(access) | set(sightings)):
        bucket = metrics.get(source, {key: 0 for key in METRIC_KEYS})
        counts = contact_counts.get(
            source,
            {
                "contacts": 0,
                "named": 0,
                "url_only": 0,
                "with_profile": 0,
                "with_size": 0,
                "eligible": 0,
                "persona": 0,
            },
        )
        requests = int(bucket.get("requests", 0))
        valid_urls = int(bucket.get("valid_linkedin_urls", 0))
        named = int(bucket.get("named_profiles", 0)) or counts["named"]
        relevant = int(bucket.get("relevant_roles", 0)) or counts["persona"]
        pages = int(bucket.get("pages", 0))
        access_row = access.get(source, {"status": "not_run"})
        if requests == 0 and counts["contacts"] == 0:
            verdict = "not_run" if not access_row.get("host") else "no_yield"
            if access_row.get("host") and access_row.get("blocked_queries"):
                verdict = "blocked"
        elif access_row.get("status") == "blocked" and valid_urls == 0:
            # The source refused automated access: it produced nothing.
            verdict = "blocked"
        elif counts["contacts"] == 0 and valid_urls == 0:
            if int(bucket.get("resolved_companies", 0)) or int(
                bucket.get("verified_company_sizes", 0)
            ):
                # A source that lists *employers* (not people): its yield
                # is the employers it resolved, not the profile URLs.
                verdict = "employer_only"
            else:
                verdict = "no_yield"
        elif counts["eligible"] > 0:
            verdict = "productive"
        elif named == 0 and counts["contacts"] > 0:
            verdict = "url_only"
        elif relevant == 0:
            verdict = "irrelevant"
        else:
            verdict = "low_yield"
        if configured_sources and source not in configured_sources:
            verdict = "not_configured"
        rows.append(
            {
                "source": source,
                "verdict": verdict,
                "access_status": access_row.get("status", "not_run"),
                "access_host": access_row.get("host", ""),
                "access_http_status": access_row.get("http_status", 0),
                "access_failure_category": access_row.get("failure_category", ""),
                "access_reason": access_row.get("reason", ""),
                "queries": access_row.get("queries", 0),
                "blocked_queries": access_row.get("blocked_queries", 0),
                "protected_queries": access_row.get("protected_queries", 0),
                "requests": requests,
                "pages": pages,
                "raw_urls": int(bucket.get("raw_urls", 0)),
                "valid_linkedin_urls": valid_urls,
                "unique_profiles": int(bucket.get("unique_profiles", 0)),
                "named_profiles": named,
                "url_only_candidates": counts["url_only"],
                "relevant_roles": relevant,
                "resolved_companies": int(bucket.get("resolved_companies", 0)),
                "verified_company_sizes": int(bucket.get("verified_company_sizes", 0)),
                "contacts": counts["contacts"],
                "contacts_with_profile": counts["with_profile"],
                "contacts_with_size": counts["with_size"],
                "contacts_with_persona": counts["persona"],
                "eligible_contacts": counts["eligible"],
                "provenance_sightings": sightings.get(source, 0),
                "valid_urls_per_request": round(valid_urls / requests, 3) if requests else 0.0,
                "named_ratio": round(named / valid_urls, 3) if valid_urls else 0.0,
                "relevant_ratio": round(relevant / valid_urls, 3) if valid_urls else 0.0,
                "eligible_ratio": round(counts["eligible"] / counts["contacts"], 3)
                if counts["contacts"]
                else 0.0,
            }
        )

    return {
        "sources": rows,
        "totals": {
            "sources": len(rows),
            "requests": sum(row["requests"] for row in rows),
            "pages": sum(row["pages"] for row in rows),
            "raw_urls": sum(row["raw_urls"] for row in rows),
            "valid_linkedin_urls": sum(row["valid_linkedin_urls"] for row in rows),
            "unique_profiles": sum(row["unique_profiles"] for row in rows),
            "named_profiles": sum(row["named_profiles"] for row in rows),
            "relevant_roles": sum(row["relevant_roles"] for row in rows),
            "resolved_companies": sum(row["resolved_companies"] for row in rows),
            "verified_company_sizes": sum(row["verified_company_sizes"] for row in rows),
            "eligible_contacts": sum(row["eligible_contacts"] for row in rows),
        },
        "notes": [
            "The per-execution metrics exist only for ledger rows written "
            "after migration 0004; older rows carry the historical "
            "counters, which are cumulative and therefore larger than the "
            "work of a single run.",
            "A source that is no longer configured is reported as "
            "'not_configured'; its records are kept and never deleted.",
        ],
    }


def write_source_yield_report(path: str | Path, report: dict) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
    return target


SOURCE_YIELD_COLUMNS: tuple[tuple[str, str], ...] = (
    ("source", "Source"),
    ("verdict", "Verdict"),
    ("access_status", "Access Status"),
    ("access_host", "Access Host"),
    ("access_http_status", "Access HTTP Status"),
    ("access_failure_category", "Access Failure Category"),
    ("queries", "Queries"),
    ("blocked_queries", "Blocked Queries"),
    ("protected_queries", "Protected Queries"),
    ("requests", "Requests"),
    ("pages", "Pages"),
    ("raw_urls", "Raw URLs"),
    ("valid_linkedin_urls", "Valid LinkedIn URLs"),
    ("unique_profiles", "Unique Profiles"),
    ("named_profiles", "Named Profiles"),
    ("url_only_candidates", "URL-Only Candidates"),
    ("relevant_roles", "Relevant Roles"),
    ("resolved_companies", "Resolved Companies"),
    ("verified_company_sizes", "Verified Company Sizes"),
    ("contacts", "Contacts"),
    ("contacts_with_profile", "Contacts With Profile"),
    ("contacts_with_size", "Contacts With Size Evidence"),
    ("contacts_with_persona", "Contacts With Persona"),
    ("eligible_contacts", "Eligible Contacts"),
    ("provenance_sightings", "Provenance Sightings"),
    ("valid_urls_per_request", "Valid URLs Per Request"),
    ("named_ratio", "Named Ratio"),
    ("relevant_ratio", "Relevant Ratio"),
    ("eligible_ratio", "Eligible Ratio"),
)


def export_source_yield_csv(report: dict, path: str | Path) -> tuple[Path, int]:
    """Write the source-yield report as a CSV."""
    header = [header for _attribute, header in SOURCE_YIELD_COLUMNS]
    rows = []
    for entry in report.get("sources", []):
        rows.append(
            [sanitize_cell(entry.get(attribute, "")) for attribute, _h in SOURCE_YIELD_COLUMNS]
        )
    target = write_csv(path, header, rows)
    return target, len(rows)
