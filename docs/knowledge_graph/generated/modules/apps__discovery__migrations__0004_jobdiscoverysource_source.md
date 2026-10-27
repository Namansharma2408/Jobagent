---
kind: source-module
source_path: apps/discovery/migrations/0004_jobdiscoverysource_source.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 82f353172a1180d7c31a3a2f2c6d7eb1f47f8cc9e26318a39b3b528372f53e18
---

# apps/discovery/migrations/0004_jobdiscoverysource_source.py

Generated structural note. Source file is authoritative: `apps/discovery/migrations/0004_jobdiscoverysource_source.py` (sha256 `82f353172a1180d7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/migrations/0004_jobdiscoverysource_source.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 645 bytes |
| Source sha256 | `82f353172a1180d7c31a3a2f2c6d7eb1f47f8cc9e26318a39b3b528372f53e18` |

## Entry points

- `Migration` (public_class, line 7)

## Classes

- `Migration` (line 7) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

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

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

