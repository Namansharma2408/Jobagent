---
kind: source-module
source_path: apps/knowledge/analytics/cli.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 685da5827b73fa50624a38d44c23b1b8cd323cebf587606922bfad561a563e4f
---

# apps/knowledge/analytics/cli.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/cli.py` (sha256 `685da5827b73fa50…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/cli.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17209 bytes |
| Source sha256 | `685da5827b73fa50624a38d44c23b1b8cd323cebf587606922bfad561a563e4f` |

## Entry points

- `KnowledgeAnalyticsCLI` (public_class, line 15)
- `main` (public_function, line 362)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `KnowledgeAnalyticsCLI` (line 15) — CLI for knowledge analytics and curation.
  - methods: `__init__`, `health`, `analyze`, `curate`, `rebuild_index`, `snapshot`, `drift`, `gaps`, `schema`, `maintenance`, `inventory`

## Functions

- `main()` (line 362) — Main CLI entry point.

## Imports (first-party)

- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__gaps|apps/knowledge/analytics/gaps.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__indexes|apps/knowledge/analytics/indexes.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__inventory|apps/knowledge/analytics/inventory.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__schema|apps/knowledge/analytics/schema.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

