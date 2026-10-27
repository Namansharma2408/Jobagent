---
kind: source-module
source_path: apps/core/management/commands/jobagent_health.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: 537f73b66418345b2aa213e03711629f6f65638d0503e01f0cb1af922ce0f9fe
---

# apps/core/management/commands/jobagent_health.py

Generated structural note. Source file is authoritative: `apps/core/management/commands/jobagent_health.py` (sha256 `537f73b66418345b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/management/commands/jobagent_health.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1623 bytes |
| Source sha256 | `537f73b66418345b2aa213e03711629f6f65638d0503e01f0cb1af922ce0f9fe` |

## Entry points

- `Command` (public_class, line 10)
- `jobagent_health` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 10) — inherits BaseCommand
  - methods: `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `name_heuristic`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

