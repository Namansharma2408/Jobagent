---
kind: source-module
source_path: apps/application_intelligence/resume/evidence_selector.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 4400b4ac91334850f1f406f3ee627f03c8b73229abe225a54e95ee8f17b0c7eb
---

# apps/application_intelligence/resume/evidence_selector.py

> Application Intelligence — Evidence Selector for Resume. Selects and prioritizes candidate evidence for resume tailoring.

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/evidence_selector.py` (sha256 `4400b4ac91334850…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/evidence_selector.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6493 bytes |
| Source sha256 | `4400b4ac91334850f1f406f3ee627f03c8b73229abe225a54e95ee8f17b0c7eb` |

## Entry points

- `ResumeEvidenceSelector` (public_class, line 13)

## Classes

- `ResumeEvidenceSelector` (line 13) — Selects evidence for resume tailoring based on job requirements.
  - methods: `__init__`, `select_for_job`, `_score_employment`, `_score_project`, `_score_achievement`, `get_evidence_for_section`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

