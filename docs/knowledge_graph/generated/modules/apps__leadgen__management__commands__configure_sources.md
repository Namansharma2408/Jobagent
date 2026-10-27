---
kind: source-module
source_path: apps/leadgen/management/commands/configure_sources.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 9b4b7f6e7a3f9b61fd64b6e6b3bcbd251cf2975df950bc0bf8cad41d4c02ade2
---

# apps/leadgen/management/commands/configure_sources.py

> Configure the data sources used by the discovery system. Examples:: python manage.py configure_sources list python manage.py configure_sources add --name linkedin_export --type linkedin_export \ --permission-basis user_provided_export python manage.py configure_sources enable --name licensed_api python manage.py configure_sources disable --name csv_import python manage.py configure_sources set-bu…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/configure_sources.py` (sha256 `9b4b7f6e7a3f9b61…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/configure_sources.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5055 bytes |
| Source sha256 | `9b4b7f6e7a3f9b61fd64b6e6b3bcbd251cf2975df950bc0bf8cad41d4c02ade2` |

## Entry points

- `Command` (public_class, line 25)
- `configure_sources` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 25) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

