---
kind: source-module
source_path: apps/application_intelligence/questions/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 204e7ca371204f8b376546d0ff387f7e51e6295fdd3c8b250f07e7156ff87d4c
---

# apps/application_intelligence/questions/__init__.py

> Question Intelligence Engine - Form question extraction, normalization, and classification.

Generated structural note. Source file is authoritative: `apps/application_intelligence/questions/__init__.py` (sha256 `204e7ca371204f8b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/questions/__init__.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1382 bytes |
| Source sha256 | `204e7ca371204f8b376546d0ff387f7e51e6295fdd3c8b250f07e7156ff87d4c` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__questions__classifier|apps/application_intelligence/questions/classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__normalizer|apps/application_intelligence/questions/normalizer.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__schemas|apps/application_intelligence/questions/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

