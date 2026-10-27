---
kind: source-module
source_path: apps/leadgen/management/commands/deduplicate_contacts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: de5de572889b67973e4818dd68489bc248c817c95c23f70554bfd4d15441eb0b
---

# apps/leadgen/management/commands/deduplicate_contacts.py

> Deduplicate contacts. python manage.py deduplicate_contacts python manage.py deduplicate_contacts --limit 5000

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/deduplicate_contacts.py` (sha256 `de5de572889b6797…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/deduplicate_contacts.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 967 bytes |
| Source sha256 | `de5de572889b67973e4818dd68489bc248c817c95c23f70554bfd4d15441eb0b` |

## Entry points

- `Command` (public_class, line 16)
- `deduplicate_contacts` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 16) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`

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

