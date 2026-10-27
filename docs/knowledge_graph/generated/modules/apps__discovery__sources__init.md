---
kind: source-module
source_path: apps/discovery/sources/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: e58313c0781e0c2d9893206af4eaa8a28f4e109c7cfb2fdfaf5356608b80a613
---

# apps/discovery/sources/__init__.py

> Centralized job-source registry + source-driven discovery engine. Layering (infrastructure first, providers plug in):: JobSource rows (SOURCE REGISTRY: configuration/data) | v ATSProviderRegistry (PROVIDER REGISTRY: Python implementations) | v DiscoveryEngine (SearchRequest -> eligible sources -> providers) | v NormalizedJob (existing model) -> upsert/dedup -> filter/score | v DiscoveredJob (exis…

Generated structural note. Source file is authoritative: `apps/discovery/sources/__init__.py` (sha256 `e58313c0781e0c2d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/sources/__init__.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1158 bytes |
| Source sha256 | `e58313c0781e0c2d9893206af4eaa8a28f4e109c7cfb2fdfaf5356608b80a613` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__sources__capabilities|apps/discovery/sources/capabilities.py]] — evidence: `static_import`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__management__commands__job_pipeline|apps/discovery/management/commands/job_pipeline.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__source_registry|apps/discovery/management/commands/source_registry.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

