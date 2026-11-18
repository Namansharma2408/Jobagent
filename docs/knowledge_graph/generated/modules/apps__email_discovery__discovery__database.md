---
kind: source-module
source_path: apps/email_discovery/discovery/database.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 75d634d977d577e15c583d3e851ec9351e4abdfe96f511ef7be4d89b7af577ae
---

# apps/email_discovery/discovery/database.py

> Database Lookup Provider — checks existing JobAgent database for emails.

Generated structural note. Source file is authoritative: `apps/email_discovery/discovery/database.py` (sha256 `75d634d977d577e1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/discovery/database.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1941 bytes |
| Source sha256 | `75d634d977d577e15c583d3e851ec9351e4abdfe96f511ef7be4d89b7af577ae` |

## Entry points

- `DatabaseLookupProvider` (public_class, line 19)

## Classes

- `DatabaseLookupProvider` (line 19) — inherits EmailDiscoveryProvider — Check existing JobAgent database for previously discovered emails.
  - methods: `discover`, `health_check`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

