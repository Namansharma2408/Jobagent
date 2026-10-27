---
kind: source-module
source_path: apps/applications/providers/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 11f659d95418465bc6e243942af3b189e59ba6683d041cfceeca91d428304dbf
---

# apps/applications/providers/base.py

> Application provider contract. A provider owns the authenticated browser work for one application surface (LinkedIn Easy Apply, Greenhouse, a career page, ...). It must never perform broad discovery searches.

Generated structural note. Source file is authoritative: `apps/applications/providers/base.py` (sha256 `11f659d95418465b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/providers/base.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 858 bytes |
| Source sha256 | `11f659d95418465bc6e243942af3b189e59ba6683d041cfceeca91d428304dbf` |

## Entry points

- `ApplicationUnknownOutcome` (public_class, line 14)
- `ApplicationOutcome` (public_class, line 19) — via `dataclass`
- `ApplicationProvider` (public_class, line 26)

## Classes

- `ApplicationUnknownOutcome` (line 14) — inherits RuntimeError — Raised when the submission outcome cannot be verified.
- `ApplicationOutcome` (line 19)
- `ApplicationProvider` (line 26) — inherits Protocol
  - methods: `revalidate`, `apply`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__providers__init|apps/applications/providers/__init__.py]] — evidence: `static_import`
- [[apps__applications__providers__fake|apps/applications/providers/fake.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

