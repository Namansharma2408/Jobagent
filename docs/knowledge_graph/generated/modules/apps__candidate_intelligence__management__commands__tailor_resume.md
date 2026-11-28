---
kind: source-module
source_path: apps/candidate_intelligence/management/commands/tailor_resume.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 56fe28cc9ce5e91c58e782fdd2d62d362685b860b67cd28cf11c3c2eae56baa2
---

# apps/candidate_intelligence/management/commands/tailor_resume.py

> Build the per-job resume the application agent would upload. Examples:: python manage.py tailor_resume --discovered-job 2411 python manage.py tailor_resume --jd-file jd.txt --title "AI Engineer" --company Acme python manage.py tailor_resume --discovered-job 2411 --show-diff Only reorders ``data/resume.tex``; never rewrites text (ADR-0009).

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/management/commands/tailor_resume.py` (sha256 `56fe28cc9ce5e91c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/management/commands/tailor_resume.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3883 bytes |
| Source sha256 | `56fe28cc9ce5e91c58e782fdd2d62d362685b860b67cd28cf11c3c2eae56baa2` |

## Entry points

- `Command` (public_class, line 26)
- `tailor_resume` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 26) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`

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

