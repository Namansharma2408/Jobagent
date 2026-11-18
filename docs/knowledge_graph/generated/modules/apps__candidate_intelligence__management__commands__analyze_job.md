---
kind: source-module
source_path: apps/candidate_intelligence/management/commands/analyze_job.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: adf08fc70e4f24f6814900b6957be2d650e2ee5667deece0b9d297050696927b
---

# apps/candidate_intelligence/management/commands/analyze_job.py

> Management command to analyze a job description.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/management/commands/analyze_job.py` (sha256 `adf08fc70e4f24f6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/management/commands/analyze_job.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3503 bytes |
| Source sha256 | `adf08fc70e4f24f6814900b6957be2d650e2ee5667deece0b9d297050696927b` |

## Entry points

- `Command` (public_class, line 8)
- `analyze_job` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 8) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__jd_intelligence|apps/application_intelligence/context/jd_intelligence.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

