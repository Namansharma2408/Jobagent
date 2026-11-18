---
kind: source-module
source_path: apps/leadgen/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 678259af3b3248cf4d35f0a8c9109518158f4283e7212cd67aa6334dcf8c1555
---

# apps/leadgen/admin.py

Generated structural note. Source file is authoritative: `apps/leadgen/admin.py` (sha256 `678259af3b3248cf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/admin.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2130 bytes |
| Source sha256 | `678259af3b3248cf4d35f0a8c9109518158f4283e7212cd67aa6334dcf8c1555` |

## Entry points

- `CompanyAdmin` (public_class, line 14) — via `admin.register(Company)`
- `ContactAdmin` (public_class, line 29) — via `admin.register(Contact)`
- `ContactSourceRecordAdmin` (public_class, line 46) — via `admin.register(ContactSourceRecord)`
- `SearchQueryRecordAdmin` (public_class, line 52) — via `admin.register(SearchQueryRecord)`
- `DiscoveryLedgerEntryAdmin` (public_class, line 66) — via `admin.register(DiscoveryLedgerEntry)`
- `ReviewItemAdmin` (public_class, line 72) — via `admin.register(ReviewItem)`

## Classes

- `CompanyAdmin` (line 14) — inherits admin.ModelAdmin
- `ContactAdmin` (line 29) — inherits admin.ModelAdmin
- `ContactSourceRecordAdmin` (line 46) — inherits admin.ModelAdmin
- `SearchQueryRecordAdmin` (line 52) — inherits admin.ModelAdmin
- `DiscoveryLedgerEntryAdmin` (line 66) — inherits admin.ModelAdmin
- `ReviewItemAdmin` (line 72) — inherits admin.ModelAdmin

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

