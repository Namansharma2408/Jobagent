---
kind: source-module
source_path: apps/core/errors.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: 50c467a590668a3ac67b855e753801837cfb40d5d02ac9826bf8a72816ea4311
---

# apps/core/errors.py

> Run-log error classification, ported verbatim from the FastAPI era.

Generated structural note. Source file is authoritative: `apps/core/errors.py` (sha256 `50c467a590668a3a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/errors.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4595 bytes |
| Source sha256 | `50c467a590668a3ac67b855e753801837cfb40d5d02ac9826bf8a72816ea4311` |

## Entry points

- `explain_error` (public_function, line 90)

## Classes

- None.

## Functions

- `explain_error(note: str)` (line 90)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__analytics__views|apps/analytics/views.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

