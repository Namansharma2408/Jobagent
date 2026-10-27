---
kind: source-module
source_path: apps/knowledge/analytics/legacy.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ab6a692d15991959f03f7450dc3f8af8775380a1658aea25d80b7e0d975bd606
---

# apps/knowledge/analytics/legacy.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/legacy.py` (sha256 `ab6a692d15991959…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/legacy.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9042 bytes |
| Source sha256 | `ab6a692d15991959f03f7450dc3f8af8775380a1658aea25d80b7e0d975bd606` |

## Entry points

- `LegacyEntry` (public_class, line 13) — via `dataclass`
- `LegacyAnalyzer` (public_class, line 28)
- `create_legacy_analyzer` (public_function, line 212)

## Classes

- `LegacyEntry` (line 13) — A legacy knowledge entry with analysis.
- `LegacyAnalyzer` (line 28) — Analyzes legacy question→answer records for migration potential.
  - methods: `__init__`, `classify_all`, `_classify_entry`, `get_detailed_analysis`, `find_redundancy_candidates`, `find_migration_candidates`

## Functions

- `create_legacy_analyzer(core: KnowledgeCore)` (line 212) — Create a legacy analyzer.

## Imports (first-party)

- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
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

