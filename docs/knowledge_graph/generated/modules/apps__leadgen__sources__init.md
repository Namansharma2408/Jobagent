---
kind: source-module
source_path: apps/leadgen/sources/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 36931a4fe50b58b94fc737a52754f3259b8ebcb196cf42bd0cb8cb65e600da40
---

# apps/leadgen/sources/__init__.py

> Pluggable contact sources for the lead-discovery subsystem.

Generated structural note. Source file is authoritative: `apps/leadgen/sources/__init__.py` (sha256 `36931a4fe50b58b9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/__init__.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1138 bytes |
| Source sha256 | `36931a4fe50b58b94fc737a52754f3259b8ebcb196cf42bd0cb8cb65e600da40` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__csv_import|apps/leadgen/sources/csv_import.py]] — evidence: `static_import`
- [[apps__leadgen__sources__licensed_api|apps/leadgen/sources/licensed_api.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`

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

