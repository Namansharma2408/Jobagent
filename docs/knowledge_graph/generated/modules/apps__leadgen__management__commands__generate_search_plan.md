---
kind: source-module
source_path: apps/leadgen/management/commands/generate_search_plan.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: ef0e4d5d9dfff7a105224665d1db1cab38256ba432dd5a0236477a2473281999
---

# apps/leadgen/management/commands/generate_search_plan.py

> Generate the global search plan (query registry). Examples:: python manage.py generate_search_plan --source linkedin_export --dry-run python manage.py generate_search_plan --source licensed_api --personas tier_a_direct_technical_hiring python manage.py generate_search_plan --countries "Germany,India,United Kingdom" --industries "Software & SaaS" The plan is made of narrow queries: one persona, on…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/generate_search_plan.py` (sha256 `ef0e4d5d9dfff7a1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/generate_search_plan.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5346 bytes |
| Source sha256 | `ef0e4d5d9dfff7a105224665d1db1cab38256ba432dd5a0236477a2473281999` |

## Entry points

- `Command` (public_class, line 25)
- `generate_search_plan` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 25) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `static_import`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`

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

