---
kind: source-module
source_path: apps/knowledge/analytics/schema.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 6c6ce15f6a7bf245d8bd8e667469320e69cfaee8039febd6360b3c0b17e973b6
---

# apps/knowledge/analytics/schema.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/schema.py` (sha256 `6c6ce15f6a7bf245…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/schema.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17983 bytes |
| Source sha256 | `6c6ce15f6a7bf245d8bd8e667469320e69cfaee8039febd6360b3c0b17e973b6` |

## Entry points

- `Migration` (public_class, line 13) — via `dataclass`
- `SchemaVersionInfo` (public_class, line 42) — via `dataclass`
- `SchemaVersionManager` (public_class, line 62)
- `create_schema_manager` (public_function, line 451)

## Classes

- `Migration` (line 13) — A schema migration definition.
  - methods: `to_dict`, `from_dict`
- `SchemaVersionInfo` (line 42) — Schema version information for a data store.
  - methods: `to_dict`
- `SchemaVersionManager` (line 62) — Manages schema versions and migrations for knowledge stores.
  - methods: `__init__`, `_register_default_migrations`, `register_migration`, `register_migration_function`, `get_version_info`, `_check_facts_version`, `_check_knowledge_version`, `_check_semantic_mappings_version`, `_check_patterns_version`, `_check_clusters_version`, `_check_entities_version`, `_check_option_semantics_version`, `_check_candidates_version`, `run_migrations`, `_find_applicable_migrations`, `_apply_migration`, `_create_migration_backup`, `_record_migration`, `get_migration_history`, `verify_compatibility`

## Functions

- `create_schema_manager(core: KnowledgeCore)` (line 451) — Create a schema version manager.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `config/migrations_registry.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

