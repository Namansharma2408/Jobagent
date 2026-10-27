---
kind: source-module
source_path: apps/knowledge/compilation/report.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: d9cd39e25cfd5e61ef5e241a10d4aea03574736484891cb16d01995aa2895c32
---

# apps/knowledge/compilation/report.py

Generated structural note. Source file is authoritative: `apps/knowledge/compilation/report.py` (sha256 `d9cd39e25cfd5e61…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/compilation/report.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4355 bytes |
| Source sha256 | `d9cd39e25cfd5e61ef5e241a10d4aea03574736484891cb16d01995aa2895c32` |

## Entry points

- `build_regression_corpus` (public_function, line 6)
- `render_report` (public_function, line 25)

## Classes

- None.

## Functions

- `build_regression_corpus(disposition_rows: list[dict])` (line 6)
- `render_report(artifacts: dict)` (line 25)
- `_pct(n: int, d: int)` (line 88)

## Imports (first-party)

- [[apps__knowledge__compilation__compiler|apps/knowledge/compilation/compiler.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__compilation__pipeline|apps/knowledge/compilation/pipeline.py]] — evidence: `static_import`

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

