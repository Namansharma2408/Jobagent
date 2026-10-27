---
kind: source-module
source_path: apps/leadgen/sources/operator_store.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 3777a89e9b43971981b76280f9a336b3bff7175cce6d144c75941e42f564f177
---

# apps/leadgen/sources/operator_store.py

> Adapter for the operator's own people store. The JobAgent project already collects candidate records from a company's people page using the operator's **own authorized session** (the ``linkedin_people_candidates`` table in ``data/jobagent.db``). Those records are the operator's data and are already inside the project database. This adapter imports that store into the lead-discovery subsystem. It…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/operator_store.py` (sha256 `3777a89e9b439719…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/operator_store.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8943 bytes |
| Source sha256 | `3777a89e9b43971981b76280f9a336b3bff7175cce6d144c75941e42f564f177` |

## Entry points

- `read_store_rows` (public_function, line 83)
- `rows_to_records` (public_function, line 120)
- `OperatorStoreAdapter` (public_class, line 156)

## Classes

- `OperatorStoreAdapter` (line 156) — inherits ContactSourceAdapter — Import the records the operator already collected.
  - methods: `store_path`, `table`, `fetch`, `import_file`, `export_to_csv`, `read_text`

## Functions

- `_timestamp(value)` (line 69) — Convert a store epoch timestamp into an aware datetime.
- `read_store_rows(store_path: str | Path | None=None, *, table: str=DEFAULT_TABLE)` (line 83) — Read the candidate rows of the operator's store. A missing store or table is an error with an explanatory message - never an empty result that would look like a successful import.
- `rows_to_records(rows: list[dict], *, source_name: str)` (line 120) — Normalize store rows into canonical contact records.

## Imports (first-party)

- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__csv_import|apps/leadgen/sources/csv_import.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

