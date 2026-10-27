---
kind: source-module
source_path: apps/knowledge/knowledge.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: e53d1f308f441e5a75fb69c0933727b4f4c90bcf051d5cf41722487d46242a99
---

# apps/knowledge/knowledge.py

Generated structural note. Source file is authoritative: `apps/knowledge/knowledge.py` (sha256 `e53d1f308f441e5a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/knowledge.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6226 bytes |
| Source sha256 | `e53d1f308f441e5a75fb69c0933727b4f4c90bcf051d5cf41722487d46242a99` |

## Entry points

- `KnowledgeBase` (public_class, line 10)

## Classes

- `KnowledgeBase` (line 10) — Human-editable persistent knowledge store. `answers` is authoritative. Manual edits should use: source = "user" confidence = 1.0
  - methods: `__init__`, `_canonical`, `_load`, `_flush`, `get_answer`, `save_answer`, `record_unknown`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__form|apps/applications/form.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

