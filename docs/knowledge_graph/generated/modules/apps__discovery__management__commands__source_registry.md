---
kind: source-module
source_path: apps/discovery/management/commands/source_registry.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 86b94a935f2bb55e5129cbbc43f7501f78d8caaaa30b4f42be183abdcc5a4b7e
---

# apps/discovery/management/commands/source_registry.py

> Source-registry management: add/enable/disable/update/list/health/seed. Follows the existing ``ats_discover`` command style (subcommands, dry-run by default for discovery). Examples:: python manage.py source_registry seed python manage.py source_registry list python manage.py source_registry add --name Acme --provider greenhouse --identifier acme python manage.py source_registry disable 3 python…

Generated structural note. Source file is authoritative: `apps/discovery/management/commands/source_registry.py` (sha256 `86b94a935f2bb55e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/management/commands/source_registry.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11993 bytes |
| Source sha256 | `86b94a935f2bb55e5129cbbc43f7501f78d8caaaa30b4f42be183abdcc5a4b7e` |

## Entry points

- `Command` (public_class, line 37)
- `source_registry` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 37) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_handle_add`, `_handle_list`, `_handle_enable`, `_handle_disable`, `_handle_update`, `_handle_health`, `_handle_seed`, `_handle_discover`, `_csv`

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__sources__init|apps/discovery/sources/__init__.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `name_heuristic`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/job_sources_seed.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

