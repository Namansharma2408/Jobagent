---
kind: source-module
source_path: apps/applications/exploration/selection.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 513c0358adc07ccc57c358398e8ab100bb1bfc8da5b9290a7a270c8961697800
---

# apps/applications/exploration/selection.py

> Diverse job selection for exploration (no duplicate jobs created).

Generated structural note. Source file is authoritative: `apps/applications/exploration/selection.py` (sha256 `513c0358adc07ccc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/selection.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 782 bytes |
| Source sha256 | `513c0358adc07ccc57c358398e8ab100bb1bfc8da5b9290a7a270c8961697800` |

## Entry points

- `select_diverse` (public_function, line 6)

## Classes

- None.

## Functions

- `select_diverse(jobs: list, *, limit: int=10)` (line 6) — Round-robin across companies, then fill by score order.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`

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

