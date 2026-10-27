---
kind: source-module
source_path: apps/leadgen/exports.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 8e7ef206eccf1ba7dd272a47393554bad07513c9360d89b01e8a1047144f443c
---

# apps/leadgen/exports.py

> Exports: contacts.csv, contacts.xlsx, companies.csv, review_queue.csv and discovery_report.json. Guarantees: * UTF-8 output that opens correctly in Excel and Google Sheets (the CSV is written with a BOM, the XLSX stores text as text); * CSV formula injection is neutralised - a cell that starts with ``=``, ``+``, ``-``, ``@``, TAB or CR is prefixed with an apostrophe; * opt-out and do-not-contact…

Generated structural note. Source file is authoritative: `apps/leadgen/exports.py` (sha256 `8e7ef206eccf1ba7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/exports.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 37311 bytes |
| Source sha256 | `8e7ef206eccf1ba7dd272a47393554bad07513c9360d89b01e8a1047144f443c` |

## Entry points

- `sanitize_cell` (public_function, line 113)
- `write_csv` (public_function, line 138)
- `filter_contacts` (public_function, line 149)
- `export_contacts_csv` (public_function, line 203)
- `export_companies_csv` (public_function, line 211)
- `export_review_queue_csv` (public_function, line 227)
- `verify_export_files` (public_function, line 239)
- `export_contacts_xlsx` (public_function, line 313)
- `build_discovery_report` (public_function, line 376)
- `audit_eligible_contacts` (public_function, line 561)
- `write_discovery_report` (public_function, line 631)
- `build_source_yield_report` (public_function, line 658)
- `write_source_yield_report` (public_function, line 889)
- `export_source_yield_csv` (public_function, line 930)

## Classes

- None.

## Functions

- `sanitize_cell(value)` (line 113) — Neutralise spreadsheet formula injection and normalise newlines.
- `_row_values(contact: Contact, columns: Iterable[tuple[str, str]])` (line 131)
- `write_csv(path: str | Path, header: list[str], rows: list[list[str]])` (line 138) — Write a UTF-8 (BOM) CSV file.
- `filter_contacts(queryset, *, min_employees: int | None=None, max_employees: int | None=None, country: str | None=None, region: str | None=None, persona: str | None=None, industry: str | None=None, min_lead_score: float | None=None, max_lead_score: float | None=None, verification_status: str | None=None, hiring_relevance: str | None=None, outreach_status: str | None=None, include_suppressed: bool=False)` (line 149) — Apply the supported export filters.
- `export_contacts_csv(queryset, path: str | Path)` (line 203) — Write ``contacts.csv``. Returns ``(path, row_count)``.
- `export_companies_csv(queryset, path: str | Path)` (line 211) — Write ``companies.csv`` with one row per unique company.
- `export_review_queue_csv(queryset, path: str | Path)` (line 227) — Write ``review_queue.csv``.
- `verify_export_files(*, csv_path: str | Path | None=None, xlsx_path: str | Path | None=None, expected_rows: int | None=None)` (line 239) — Re-open the written exports and check that they are usable. The check re-reads the files from disk (it never trusts the writer) and verifies the header, the row count and that the columns that must c…
- `export_contacts_xlsx(queryset, path: str | Path)` (line 313) — Write ``contacts.xlsx`` with frozen header, filters and widths.
- `build_discovery_report(*, config=None)` (line 376) — Build the discovery report: coverage, counts, errors, quality. The report is an audit of what is actually in the database. It never claims more than the rows support: the eligible count is the number…
- `_employer_countries(contacts: list[Contact])` (line 544) — How many contacts each employer's country accounts for. The country of a *contact* is only recorded when the collected record exposed it; the country of the *employer* comes from the public article o…
- `audit_eligible_contacts(contacts: list[Contact], *, min_employees: int=50, max_employees: int=5000)` (line 561) — Check that every eligible contact really passes every gate. An eligible contact must have * a **valid professional profile URL** (the documented profile path, not a company or job page); * a **releva…
- `write_discovery_report(path: str | Path, report: dict)` (line 631)
- `build_source_yield_report(*, config=None)` (line 658) — Which sources actually produce usable professional profile URLs. The report answers three questions per source: * **does it work at all?** - the observed access result (the hostname, the HTTP status…
- `write_source_yield_report(path: str | Path, report: dict)` (line 889)
- `export_source_yield_csv(report: dict, path: str | Path)` (line 930) — Write the source-yield report as a CSV.

## Imports (first-party)

- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__export_contacts|apps/leadgen/management/commands/export_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__export_review_queue|apps/leadgen/management/commands/export_review_queue.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__show_discovery_report|apps/leadgen/management/commands/show_discovery_report.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__source_yield_report|apps/leadgen/management/commands/source_yield_report.py]] — evidence: `static_import`
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `static_import`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `test_reference`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

