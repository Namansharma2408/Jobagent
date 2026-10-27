---
kind: source-module
source_path: apps/leadgen/migrations/0001_initial.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: e6813c115ca87f2175ccf7b7b7ca853c983c6e612217b707e99c650c3d38cbaf
---

# apps/leadgen/migrations/0001_initial.py

Generated structural note. Source file is authoritative: `apps/leadgen/migrations/0001_initial.py` (sha256 `e6813c115ca87f21…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/migrations/0001_initial.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17447 bytes |
| Source sha256 | `e6813c115ca87f2175ccf7b7b7ca853c983c6e612217b707e99c650c3d38cbaf` |

## Entry points

- `Migration` (public_class, line 8)

## Classes

- `Migration` (line 8) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

