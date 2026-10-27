---
kind: source-module
source_path: apps/browser/state.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 07d1a1c81900dbe0d24397c20abb70e0e14913b578e0a8fee7e2ac90b38302bb
---

# apps/browser/state.py

Generated structural note. Source file is authoritative: `apps/browser/state.py` (sha256 `07d1a1c81900dbe0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/state.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1439 bytes |
| Source sha256 | `07d1a1c81900dbe0d24397c20abb70e0e14913b578e0a8fee7e2ac90b38302bb` |

## Entry points

- `WorkflowState` (public_class, line 7)
- `Candidate` (public_class, line 19) — via `dataclass`
- `Control` (public_class, line 29) — via `dataclass`
- `NavigationControl` (public_class, line 36) — via `dataclass`
- `PageState` (public_class, line 45) — via `dataclass`

## Classes

- `WorkflowState` (line 7) — inherits str, Enum
- `Candidate` (line 19)
- `Control` (line 29)
- `NavigationControl` (line 36)
- `PageState` (line 45)

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `static_import`
- [[apps__browser__dom|apps/browser/dom.py]] — evidence: `static_import`
- [[apps__browser__validator|apps/browser/validator.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_state_machine|tests/test_state_machine.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

