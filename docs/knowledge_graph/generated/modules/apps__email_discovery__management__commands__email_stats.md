---
kind: source-module
source_path: apps/email_discovery/management/commands/email_stats.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 9716c01db068335b4ce068d9abb5f3af71a64d913831e3f7df998fc50b2248a6
---

# apps/email_discovery/management/commands/email_stats.py

> Management command for email discovery statistics.

Generated structural note. Source file is authoritative: `apps/email_discovery/management/commands/email_stats.py` (sha256 `9716c01db068335b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/management/commands/email_stats.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7978 bytes |
| Source sha256 | `9716c01db068335b4ce068d9abb5f3af71a64d913831e3f7df998fc50b2248a6` |

## Entry points

- `Command` (public_class, line 17)
- `email_stats` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 17) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `show_overview`, `show_detailed_breakdown`, `export_stats`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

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

