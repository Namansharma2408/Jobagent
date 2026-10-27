---
kind: source-module
source_path: apps/forms/context_pack.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: fec59c3dc15c68c0cbdde919534084c31e0a1b074e965cf918e1eee1722c9435
---

# apps/forms/context_pack.py

Generated structural note. Source file is authoritative: `apps/forms/context_pack.py` (sha256 `fec59c3dc15c68c0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/context_pack.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 23057 bytes |
| Source sha256 | `fec59c3dc15c68c0cbdde919534084c31e0a1b074e965cf918e1eee1722c9435` |

## Entry points

- `ContextItem` (public_class, line 14) — via `dataclass`
- `ContextPack` (public_class, line 24) — via `dataclass`
- `ContextPackBuilder` (public_class, line 60)

## Classes

- `ContextItem` (line 14) — A single fact in the context pack with source tracking.
- `ContextPack` (line 24) — Structured context pack for LLM resolution.
- `ContextPackBuilder` (line 60) — Builds targeted context packs for LLM resolution. Principles: - High signal-to-noise ratio - Category-specific profile/job fact selection - Option-aware (for select/radio/combobox) - Related-field aw…
  - methods: `__init__`, `build`, `_retrieve_knowledge`, `_select_profile_facts`, `_select_job_facts`, `_select_related_fields`, `_normalize_question`, `_apply_budgets`, `to_prompt`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

