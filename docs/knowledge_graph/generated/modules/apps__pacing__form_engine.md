---
kind: source-module
source_path: apps/pacing/form_engine.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: b7d91f3adb6dc242d70da7f27e2379aa92bdf4e1ff4e6e4bfd0bf910c3b0ecde
---

# apps/pacing/form_engine.py

> Generic form engine. Detects fields, matches them to applicant data, fills, verifies, and advances. Unknown or ambiguous questions must route to REQUIRES_HUMAN — never blindly fill.

Generated structural note. Source file is authoritative: `apps/pacing/form_engine.py` (sha256 `b7d91f3adb6dc242…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/form_engine.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5646 bytes |
| Source sha256 | `b7d91f3adb6dc242d70da7f27e2379aa92bdf4e1ff4e6e4bfd0bf910c3b0ecde` |

## Entry points

- `FieldKind` (public_class, line 15)
- `FormField` (public_class, line 30) — via `dataclass`
- `FillResult` (public_class, line 40) — via `dataclass`
- `PageLike` (public_class, line 47)
- `FormEngine` (public_class, line 56)

## Classes

- `FieldKind` (line 15) — inherits str, Enum
- `FormField` (line 30)
- `FillResult` (line 40)
- `PageLike` (line 47) — inherits Protocol
  - methods: `fill`, `select`, `check`, `upload`, `read_value`, `choose_radio`
- `FormEngine` (line 56)
  - methods: `__init__`, `match_answer`, `fill_field`, `process_fields`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`

## Related tests

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

