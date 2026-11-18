---
kind: source-module
source_path: apps/applications/intelligence/adaptive_hints.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: f81c4f31f7b143fea58f6390553be67a1c71e3b2f5344d97f20c8b0c096a86c2
---

# apps/applications/intelligence/adaptive_hints.py

Generated structural note. Source file is authoritative: `apps/applications/intelligence/adaptive_hints.py` (sha256 `f81c4f31f7b143fe…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/intelligence/adaptive_hints.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7698 bytes |
| Source sha256 | `f81c4f31f7b143fea58f6390553be67a1c71e3b2f5344d97f20c8b0c096a86c2` |

## Entry points

- `ScannerHints` (public_class, line 11) — via `dataclass`
- `ResolverHints` (public_class, line 37) — via `dataclass`
- `WorkflowHints` (public_class, line 61) — via `dataclass`
- `AdaptiveHints` (public_class, line 81) — via `dataclass`
- `build_scanner_hints` (public_function, line 105)
- `build_resolver_hints` (public_function, line 140)
- `build_workflow_hints` (public_function, line 176)
- `create_adaptive_hints` (public_function, line 198)

## Classes

- `ScannerHints` (line 11)
  - methods: `to_dict`
- `ResolverHints` (line 37)
  - methods: `to_dict`, `get_hint_for_field`
- `WorkflowHints` (line 61)
  - methods: `to_dict`
- `AdaptiveHints` (line 81)
  - methods: `to_dict`, `has_hints`

## Functions

- `build_scanner_hints(pattern: FormPattern, confidence: float)` (line 105)
- `build_resolver_hints(pattern: FormPattern, confidence: float)` (line 140)
- `build_workflow_hints(pattern: FormPattern, confidence: float)` (line 176)
- `create_adaptive_hints(pattern: FormPattern, match_confidence: float, is_fallback: bool=False)` (line 198)

## Imports (first-party)

- [[apps__applications__patterns__form_pattern|apps/applications/patterns/form_pattern.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__intelligence__init|apps/applications/intelligence/__init__.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`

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

