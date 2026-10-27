---
kind: source-module
source_path: apps/jobboards/api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 80c3f1845477e1cf840516c32ffe0573cd3ad9ac0ed73288e7605a3006d8ae75
---

# apps/jobboards/api.py

> Management API for the job-board engine services.

Generated structural note. Source file is authoritative: `apps/jobboards/api.py` (sha256 `80c3f1845477e1cf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/api.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2125 bytes |
| Source sha256 | `80c3f1845477e1cf840516c32ffe0573cd3ad9ac0ed73288e7605a3006d8ae75` |

## Entry points

- `boards_list` (public_function, line 28)
- `pages_list` (public_function, line 33)
- `recent_jobs` (public_function, line 55)

## Classes

- None.

## Functions

- `_board_payload()` (line 12)
- `boards_list(request)` (line 28) — List registered job-board adapters.
- `pages_list(request)` (line 33) — List monitored career pages with their health status.
- `recent_jobs(request)` (line 55) — Recently seen jobs across all monitored sources.

## Imports (first-party)

- [[apps__jobboards__boards__init|apps/jobboards/boards/__init__.py]] — evidence: `static_import`
- [[apps__jobboards__page_store|apps/jobboards/page_store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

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

