---
kind: source-module
source_path: apps/external_applications/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 5a311ca9c9daf37a1c154f58a1acf62ed525fd080cb158a1846485df38b005a0
---

# apps/external_applications/models.py

> Persistent queue for external (non-LinkedIn) applications.

Generated structural note. Source file is authoritative: `apps/external_applications/models.py` (sha256 `5a311ca9c9daf37a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/models.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1804 bytes |
| Source sha256 | `5a311ca9c9daf37a1c154f58a1acf62ed525fd080cb158a1846485df38b005a0` |

## Entry points

- `ExternalApplication` (public_class, line 8)

## Classes

- `ExternalApplication` (line 8) — inherits models.Model
  - methods: `__str__`

## Functions

- None.

## Data model

- `ExternalApplication` — django model, table `external_applications`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__external_applications__queue|apps/external_applications/queue.py]] — evidence: `static_import`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `static_import`

## Related tests

- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

