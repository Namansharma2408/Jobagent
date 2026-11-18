---
kind: source-module
source_path: apps/graph/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: graph
language: python
extraction: exact
sha256: 9357b2925c77f4f5d2c657971dcde3ae5a74807f4d71f8a993ac40f3f6214a4d
---

# apps/graph/admin.py

> Admin registration for the knowledge graph.

Generated structural note. Source file is authoritative: `apps/graph/admin.py` (sha256 `9357b2925c77f4f5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/graph/admin.py` |
| Subsystem | `graph` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1271 bytes |
| Source sha256 | `9357b2925c77f4f5d2c657971dcde3ae5a74807f4d71f8a993ac40f3f6214a4d` |

## Entry points

- `CandidateFactInline` (public_class, line 10)
- `CandidateEntityAdmin` (public_class, line 17) — via `admin.register(CandidateEntity)`
- `CandidateFactAdmin` (public_class, line 25) — via `admin.register(CandidateFact)`
- `CandidateRelationshipAdmin` (public_class, line 40) — via `admin.register(CandidateRelationship)`

## Classes

- `CandidateFactInline` (line 10) — inherits admin.TabularInline
- `CandidateEntityAdmin` (line 17) — inherits admin.ModelAdmin
- `CandidateFactAdmin` (line 25) — inherits admin.ModelAdmin
- `CandidateRelationshipAdmin` (line 40) — inherits admin.ModelAdmin

## Functions

- None.

## Imports (first-party)

- [[apps__graph__models|apps/graph/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

