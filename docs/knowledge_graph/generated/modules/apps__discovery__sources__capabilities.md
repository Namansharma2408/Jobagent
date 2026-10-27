---
kind: source-module
source_path: apps/discovery/sources/capabilities.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 680e15c126f7069742f557a9a215e86a280f32ff8434e8f552ca26bfdc3297ad
---

# apps/discovery/sources/capabilities.py

> Capability vocabulary + provider capability lookup. Capabilities describe what a provider's normalized output can supply so the engine knows what a source supports. No provider supports every capability; the engine treats missing data as "keep", never "drop".

Generated structural note. Source file is authoritative: `apps/discovery/sources/capabilities.py` (sha256 `680e15c126f70697…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/sources/capabilities.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1158 bytes |
| Source sha256 | `680e15c126f7069742f557a9a215e86a280f32ff8434e8f552ca26bfdc3297ad` |

## Entry points

- `provider_capabilities` (public_function, line 24)
- `supports` (public_function, line 35)

## Classes

- None.

## Functions

- `provider_capabilities(provider_name: str)` (line 24) — Capabilities advertised by a registered provider (empty if unknown).
- `supports(provider_name: str, capability: str)` (line 35) — Does ``provider_name`` advertise ``capability``?

## Imports (first-party)

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__sources__init|apps/discovery/sources/__init__.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

