---
kind: source-module
source_path: apps/leadgen/sources/csv_import.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 820957a14df8a3e750ca93a8e65bca0de2dd762c660abf72e5136cb1246779a0
---

# apps/leadgen/sources/csv_import.py

> Manual import adapter: operator-provided contact exports. This is the compliant path for every source that does not authorize automated bulk collection (LinkedIn Sales Navigator / Recruiter exports, licensed provider CSV exports, ATS recruiting lists, hand-curated sheets). The operator imports a file the operator is authorized to process. The adapter is intentionally forgiving about *shape* and s…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/csv_import.py` (sha256 `820957a14df8a3e7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/csv_import.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10761 bytes |
| Source sha256 | `820957a14df8a3e750ca93a8e65bca0de2dd762c660abf72e5136cb1246779a0` |

## Entry points

- `build_column_map` (public_function, line 110)
- `parse_csv_text` (public_function, line 155)
- `CsvImportAdapter` (public_class, line 242)

## Classes

- `CsvImportAdapter` (line 242) — inherits ContactSourceAdapter — Manual import of an operator-provided contact list.
  - methods: `fetch`, `import_file`

## Functions

- `_normalize_header(value: str)` (line 106)
- `build_column_map(overrides: dict | None=None)` (line 110) — Build ``{canonical: header}`` from the default aliases.
- `_to_int(value)` (line 124)
- `_split_range(value: str)` (line 143)
- `parse_csv_text(text: str, *, source_name: str, permission_basis: str='user_provided_export', column_map: dict | None=None, source_url: str='')` (line 155) — Parse CSV text into records. Malformed rows are reported in ``errors`` and skipped. The function never raises for bad rows - a broken import must not look like a successful one, so the error count is…

## Imports (first-party)

- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__sources__init|apps/leadgen/sources/__init__.py]] — evidence: `static_import`
- [[apps__leadgen__sources__operator_store|apps/leadgen/sources/operator_store.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

