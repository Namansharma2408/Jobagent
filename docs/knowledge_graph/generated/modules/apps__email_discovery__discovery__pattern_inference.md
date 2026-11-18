---
kind: source-module
source_path: apps/email_discovery/discovery/pattern_inference.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: ff670e2d17c7a0426c7f05eab1c3ffbce90745ab01f08f452777946207faaefb
---

# apps/email_discovery/discovery/pattern_inference.py

> Pattern Inference Provider — generates candidates from learned company patterns.

Generated structural note. Source file is authoritative: `apps/email_discovery/discovery/pattern_inference.py` (sha256 `ff670e2d17c7a042…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/discovery/pattern_inference.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5606 bytes |
| Source sha256 | `ff670e2d17c7a0426c7f05eab1c3ffbce90745ab01f08f452777946207faaefb` |

## Entry points

- `PatternInferenceProvider` (public_class, line 18)

## Classes

- `PatternInferenceProvider` (line 18) — inherits EmailDiscoveryProvider — Generate email candidates using learned patterns or common conventions.
  - methods: `discover`, `_get_company_domain`, `_get_or_create_candidate`, `health_check`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__core__candidates|apps/email_discovery/core/candidates.py]] — evidence: `static_import`
- [[apps__email_discovery__core__patterns|apps/email_discovery/core/patterns.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

