---
kind: source-module
source_path: apps/leadgen/management/commands/export_review_queue.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: c9c9a9f695d6eb1651f57ca3519145d590695b600872e22d03d9be1cc49f63c2
---

# apps/leadgen/management/commands/export_review_queue.py

> Export the manual review queue. python manage.py export_review_queue python manage.py export_review_queue --output-dir data/leadgen_exports

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/export_review_queue.py` (sha256 `c9c9a9f695d6eb16…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/export_review_queue.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1694 bytes |
| Source sha256 | `c9c9a9f695d6eb1651f57ca3519145d590695b600872e22d03d9be1cc49f63c2` |

## Entry points

- `Command` (public_class, line 16)
- `export_review_queue` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 16) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `name_heuristic`
- [[tests__test_needs_review_harvest|tests/test_needs_review_harvest.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

