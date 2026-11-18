---
kind: source-module
source_path: apps/company_intel/admin_api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 0ff4ea62b574d27b73e26b582c15492544e7c536953796aadcb8ed1e67479a0b
---

# apps/company_intel/admin_api.py

> Admin API endpoints for company intelligence dashboards. Read-only JSON; no mutations. Follows the existing ``/admin/api/`` style.

Generated structural note. Source file is authoritative: `apps/company_intel/admin_api.py` (sha256 `0ff4ea62b574d27b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/admin_api.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10242 bytes |
| Source sha256 | `0ff4ea62b574d27b73e26b582c15492544e7c536953796aadcb8ed1e67479a0b` |

## Entry points

- `AdminCompanyIntelOverviewView` (public_class, line 33)
- `AdminCompanyExplorerView` (public_class, line 118)
- `AdminCompanyDetailView` (public_class, line 175)

## Classes

- `AdminCompanyIntelOverviewView` (line 33) — inherits View — Headline numbers for the company intelligence dashboard section.
  - methods: `get`
- `AdminCompanyExplorerView` (line 118) — inherits View — Filterable company list (YC batch / industry / hiring / status / search).
  - methods: `get`
- `AdminCompanyDetailView` (line 175) — inherits View — Everything persisted about one company.
  - methods: `get`

## Functions

- `_iso(value)` (line 25)
- `_waas_records()` (line 29)

## Imports (first-party)

- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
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

