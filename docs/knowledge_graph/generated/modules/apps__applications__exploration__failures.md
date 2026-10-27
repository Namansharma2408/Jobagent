---
kind: source-module
source_path: apps/applications/exploration/failures.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 2c852d38ad3e563d2a96367aa6674e2c6c3c553dc362a4bd25d52a73aa48cba2
---

# apps/applications/exploration/failures.py

> Consistent failure classification for application exploration.

Generated structural note. Source file is authoritative: `apps/applications/exploration/failures.py` (sha256 `2c852d38ad3e563d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/failures.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1623 bytes |
| Source sha256 | `2c852d38ad3e563d2a96367aa6674e2c6c3c553dc362a4bd25d52a73aa48cba2` |

## Entry points

- `ExplorationFailure` (public_class, line 8)
- `classify_exception` (public_function, line 29)

## Classes

- `ExplorationFailure` (line 8) — inherits str, Enum

## Functions

- `classify_exception(exc: BaseException)` (line 29)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

