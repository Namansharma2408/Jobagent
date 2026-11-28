---
kind: source-module
source_path: apps/candidate_intelligence/management/commands/generate_tailored_resume.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: c6d158e8dec475f329d66a09b049a7b974c1c8f57bc0f5b0e858dec1046ed39f
---

# apps/candidate_intelligence/management/commands/generate_tailored_resume.py

> Management command to generate tailored resume for a job.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/management/commands/generate_tailored_resume.py` (sha256 `c6d158e8dec475f3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/management/commands/generate_tailored_resume.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5688 bytes |
| Source sha256 | `c6d158e8dec475f329d66a09b049a7b974c1c8f57bc0f5b0e858dec1046ed39f` |

## Entry points

- `Command` (public_class, line 12)
- `generate_tailored_resume` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 12) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__jd_intelligence|apps/application_intelligence/context/jd_intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__renderers|apps/application_intelligence/resume/renderers.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__retrieval__retriever|apps/candidate_intelligence/retrieval/retriever.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

