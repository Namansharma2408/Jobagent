---
kind: source-module
source_path: apps/leadgen/management/commands/source_yield_report.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 040fd9f349f0f47861dff26e16065797d1c25e6b324c8ef534186a4ccf9fe8c7
---

# apps/leadgen/management/commands/source_yield_report.py

> Report which sources produce usable professional profile URLs. python manage.py source_yield_report python manage.py source_yield_report --output-dir data/leadgen_exports --json The report answers, per source: * **did it work?** - the observed access result: the hostname, the HTTP status and the failure category of the last refusal (or ``available``); * **what did it produce?** - requests, pages,…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/source_yield_report.py` (sha256 `040fd9f349f0f478…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/source_yield_report.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3151 bytes |
| Source sha256 | `040fd9f349f0f47861dff26e16065797d1c25e6b324c8ef534186a4ccf9fe8c7` |

## Entry points

- `Command` (public_class, line 33)
- `source_yield_report` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 33) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `name_heuristic`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

