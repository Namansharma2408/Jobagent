---
kind: source-module
source_path: apps/jobboards/boards/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: ed2b7a148449f609cb5a7a62150a062020552e3201df041c105284482ee3eb65
---

# apps/jobboards/boards/__init__.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/__init__.py` (sha256 `ed2b7a148449f609…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/__init__.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 236 bytes |
| Source sha256 | `ed2b7a148449f609cb5a7a62150a062020552e3201df041c105284482ee3eb65` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__api|apps/jobboards/api.py]] — evidence: `static_import`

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

