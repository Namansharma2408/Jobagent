---
kind: source-module
source_path: apps/applications/management/commands/harvest_needs_review.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: e9fb998975be740a78a426f4a215a2a1e15b2534512c1f054c1db2d29b35ac0c
---

# apps/applications/management/commands/harvest_needs_review.py

> Harvest unresolved questions from all needs_review applications. Usage: NEEDS_REVIEW_HARVEST_ONLY=true python manage.py harvest_needs_review --limit 5 NEEDS_REVIEW_HARVEST_ONLY=true python manage.py harvest_needs_review --no-browser

Generated structural note. Source file is authoritative: `apps/applications/management/commands/harvest_needs_review.py` (sha256 `e9fb998975be740a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/harvest_needs_review.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1340 bytes |
| Source sha256 | `e9fb998975be740a78a426f4a215a2a1e15b2534512c1f054c1db2d29b35ac0c` |

## Entry points

- `Command` (public_class, line 13)
- `harvest_needs_review` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 13) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__harvest|apps/applications/harvest.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_needs_review_harvest|tests/test_needs_review_harvest.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

