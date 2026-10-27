---
kind: source-module
source_path: apps/applications/providers/fake.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: a5d27a036947824be7b56eeb7ecb96aab132165f374f4329f0474c9747ce298e
---

# apps/applications/providers/fake.py

> Deterministic application provider for tests and dry runs.

Generated structural note. Source file is authoritative: `apps/applications/providers/fake.py` (sha256 `a5d27a036947824b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/providers/fake.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 938 bytes |
| Source sha256 | `a5d27a036947824be7b56eeb7ecb96aab132165f374f4329f0474c9747ce298e` |

## Entry points

- `FakeApplicationProvider` (public_class, line 11)

## Classes

- `FakeApplicationProvider` (line 11)
  - methods: `__init__`, `revalidate`, `apply`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__providers__base|apps/applications/providers/base.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_worker|apps/applications/management/commands/application_worker.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

