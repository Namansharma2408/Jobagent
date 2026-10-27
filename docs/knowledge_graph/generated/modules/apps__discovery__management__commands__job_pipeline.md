---
kind: source-module
source_path: apps/discovery/management/commands/job_pipeline.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 54e82816035a3ea9044e69550cb17571f80b7196029b8e48933497022c70ffa2
---

# apps/discovery/management/commands/job_pipeline.py

> Full discovery pipeline: search -> persist -> filter/score -> queue report. Runs the source-driven discovery engine and prints the Phase-35 report sections (discovery / matching / persistence / queue / health / performance). Never applies to jobs; application work stays in the application worker. Writes happen only with ``--write`` (default dry-run):: python manage.py job_pipeline --query "softwa…

Generated structural note. Source file is authoritative: `apps/discovery/management/commands/job_pipeline.py` (sha256 `54e82816035a3ea9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/management/commands/job_pipeline.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7411 bytes |
| Source sha256 | `54e82816035a3ea9044e69550cb17571f80b7196029b8e48933497022c70ffa2` |

## Entry points

- `Command` (public_class, line 25)
- `job_pipeline` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 25) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_csv`

## Functions

- None.

## Imports (first-party)

- apps/discovery/__init__.py — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__sources__init|apps/discovery/sources/__init__.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

