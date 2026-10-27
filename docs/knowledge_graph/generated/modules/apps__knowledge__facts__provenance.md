---
kind: source-module
source_path: apps/knowledge/facts/provenance.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: fe0e7a8390f350f09453e34681c5e1e41fecc7f0cc1414511140403a32212d31
---

# apps/knowledge/facts/provenance.py

Generated structural note. Source file is authoritative: `apps/knowledge/facts/provenance.py` (sha256 `fe0e7a8390f350f0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/facts/provenance.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1634 bytes |
| Source sha256 | `fe0e7a8390f350f09453e34681c5e1e41fecc7f0cc1414511140403a32212d31` |

## Entry points

- `FactChangeRecord` (public_class, line 10) — via `dataclass`
- `ProvenanceTracker` (public_class, line 21)
- `get_provenance_tracker` (public_function, line 62)

## Classes

- `FactChangeRecord` (line 10)
- `ProvenanceTracker` (line 21) — Tracks changes to facts for audit trail and debugging.
  - methods: `__init__`, `record_change`, `get_history`, `get_all_changes`

## Functions

- `get_provenance_tracker()` (line 62)

## Imports (first-party)

- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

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

