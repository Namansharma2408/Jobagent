---
kind: source-module
source_path: apps/applications/exploration/schema.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 76ceabf983ebb8beef61e09cc89b31b4422be350d0498e55892e3a9fe9b2a287
---

# apps/applications/exploration/schema.py

> Machine-readable form/question schema builders over FormField snapshots. Never stores applicant-entered values: only presence/length metadata and the question/option text needed for ontology analysis.

Generated structural note. Source file is authoritative: `apps/applications/exploration/schema.py` (sha256 `76ceabf983ebb8be…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/schema.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2919 bytes |
| Source sha256 | `76ceabf983ebb8beef61e09cc89b31b4422be350d0498e55892e3a9fe9b2a287` |

## Entry points

- `field_record` (public_function, line 14)
- `question_record` (public_function, line 48)
- `diff_fields` (public_function, line 67)

## Classes

- None.

## Functions

- `field_record(field: FormField, *, index: int)` (line 14)
- `question_record(field: FormField, *, ontology: dict[str, Any])` (line 48) — One question row: raw/normalized text + ontology match verdict.
- `diff_fields(before: list[FormField], after: list[FormField])` (line 67)

## Imports (first-party)

- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`

## Dependents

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

