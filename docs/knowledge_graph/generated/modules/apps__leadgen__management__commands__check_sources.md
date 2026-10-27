---
kind: source-module
source_path: apps/leadgen/management/commands/check_sources.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: b9f370b6402f2d49c73c7bf2eb6056b005c3c5f4b253a32dfaac792bab5c5fa1
---

# apps/leadgen/management/commands/check_sources.py

> Check that the configured sources can actually be used. python manage.py check_sources python manage.py check_sources --source web_discovery python manage.py check_sources --json The check runs **before** a discovery run, never during it. It verifies, for every configured source: * the source exists in the configuration and is enabled; * the permission basis allows the intended collection mode (b…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/check_sources.py` (sha256 `b9f370b6402f2d49…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/check_sources.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6337 bytes |
| Source sha256 | `b9f370b6402f2d49c73c7bf2eb6056b005c3c5f4b253a32dfaac792bab5c5fa1` |

## Entry points

- `Command` (public_class, line 46)
- `check_sources` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 46) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_check_source`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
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

