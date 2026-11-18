---
kind: source-module
source_path: apps/application_intelligence/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: f53e3c71420dd3add1d256f0987ebd2786faec0baa3470f9bd99901f28a521ae
---

# apps/application_intelligence/__init__.py

> Application Intelligence Engine - Job & Question Intelligence for JobAgent. This package provides: - Job Intelligence: JD extraction, normalization, classification - Question Intelligence: Form question extraction, normalization, classification Milestone 1: JD Extraction + Job Classification + Question Extraction/Classification

Generated structural note. Source file is authoritative: `apps/application_intelligence/__init__.py` (sha256 `f53e3c71420dd3ad…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/__init__.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1506 bytes |
| Source sha256 | `f53e3c71420dd3add1d256f0987ebd2786faec0baa3470f9bd99901f28a521ae` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__schemas|apps/application_intelligence/questions/schemas.py]] — evidence: `static_import`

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

