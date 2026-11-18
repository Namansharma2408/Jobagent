---
kind: source-module
source_path: apps/application_intelligence/context/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: f1a9bd7333cc319d0da1d6c01aa9b4c1f52fae12600da33230d3bcb83d4c82b3
---

# apps/application_intelligence/context/__init__.py

> Job Intelligence Engine - Job Description extraction, normalization, and classification.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/__init__.py` (sha256 `f1a9bd7333cc319d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/__init__.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2591 bytes |
| Source sha256 | `f1a9bd7333cc319d0da1d6c01aa9b4c1f52fae12600da33230d3bcb83d4c82b3` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__jd_extractor|apps/application_intelligence/context/jd_extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__job_classifier|apps/application_intelligence/context/job_classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__job_normalizer|apps/application_intelligence/context/job_normalizer.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__parser|apps/application_intelligence/context/parser.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`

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

