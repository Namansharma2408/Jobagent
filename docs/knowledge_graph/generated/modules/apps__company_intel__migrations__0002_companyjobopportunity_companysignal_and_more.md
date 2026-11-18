---
kind: source-module
source_path: apps/company_intel/migrations/0002_companyjobopportunity_companysignal_and_more.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: a49b0e30db6c88ce948481289211be62aec45fec6c0ecbcb6987cc8d6ca4cf8b
---

# apps/company_intel/migrations/0002_companyjobopportunity_companysignal_and_more.py

Generated structural note. Source file is authoritative: `apps/company_intel/migrations/0002_companyjobopportunity_companysignal_and_more.py` (sha256 `a49b0e30db6c88ce…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/migrations/0002_companyjobopportunity_companysignal_and_more.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7702 bytes |
| Source sha256 | `a49b0e30db6c88ce948481289211be62aec45fec6c0ecbcb6987cc8d6ca4cf8b` |

## Entry points

- `Migration` (public_class, line 7)

## Classes

- `Migration` (line 7) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

