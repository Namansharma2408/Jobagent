---
kind: source-module
source_path: apps/leadgen/management/commands/validate_contacts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 8cc6e502d980ee2a4681bff658ccbb0fb51c4d564ab69d1ef9b41580330674af
---

# apps/leadgen/management/commands/validate_contacts.py

> Validate stored contacts (profile, employment, company, hiring evidence). python manage.py validate_contacts --limit 500 python manage.py validate_contacts --all

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/validate_contacts.py` (sha256 `8cc6e502d980ee2a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/validate_contacts.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2342 bytes |
| Source sha256 | `8cc6e502d980ee2a4681bff658ccbb0fb51c4d564ab69d1ef9b41580330674af` |

## Entry points

- `Command` (public_class, line 20)
- `validate_contacts` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 20) — inherits BaseCommand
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

