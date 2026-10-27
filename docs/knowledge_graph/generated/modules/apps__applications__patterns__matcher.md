---
kind: source-module
source_path: apps/applications/patterns/matcher.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 3bd3b0e13680b56e67e567093038d8a3b33ac5624138de175fa20128c1da12de
---

# apps/applications/patterns/matcher.py

Generated structural note. Source file is authoritative: `apps/applications/patterns/matcher.py` (sha256 `3bd3b0e13680b56e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/patterns/matcher.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12757 bytes |
| Source sha256 | `3bd3b0e13680b56e67e567093038d8a3b33ac5624138de175fa20128c1da12de` |

## Entry points

- `PatternMatch` (public_class, line 11) — via `dataclass`
- `PatternMatcher` (public_class, line 19)

## Classes

- `PatternMatch` (line 11)
- `PatternMatcher` (line 19)
  - methods: `__init__`, `add_pattern`, `remove_pattern`, `match`, `_match_exact`, `_match_company`, `_match_global`, `_match_partial`, `_compute_similarity`, `_similarity_breakdown`, `get_patterns_by_concept`, `get_company_patterns`, `get_all_patterns`, `stats`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `static_import`
- [[apps__applications__patterns__form_pattern|apps/applications/patterns/form_pattern.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__init|apps/applications/patterns/__init__.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

