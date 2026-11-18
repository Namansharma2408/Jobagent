---
kind: source-module
source_path: apps/application_intelligence/resume/parser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: a3a308a78e74c79be98e106db1e10bcc0652d42f99064caad1aafe1772817009
---

# apps/application_intelligence/resume/parser.py

> Application Intelligence — Resume Parser. Parses master resume (PDF/text) into structured MasterResume object. Preserves original as immutable source.

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/parser.py` (sha256 `a3a308a78e74c79b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/parser.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10315 bytes |
| Source sha256 | `a3a308a78e74c79be98e106db1e10bcc0652d42f99064caad1aafe1772817009` |

## Entry points

- `ResumeParser` (public_class, line 15)

## Classes

- `ResumeParser` (line 15) — Parses resume into structured MasterResume.
  - methods: `__init__`, `parse`, `_split_sections`, `_detect_section_header`, `_extract_employment`, `_parse_employment_entry`, `_extract_projects`, `_extract_education`, `_extract_skills`, `_extract_achievements`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

