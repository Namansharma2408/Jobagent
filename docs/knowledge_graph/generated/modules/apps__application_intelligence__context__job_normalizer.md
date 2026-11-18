---
kind: source-module
source_path: apps/application_intelligence/context/job_normalizer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: b19fa92630457d5becefae8360dd9b89c0a343fcf2376067edcf90ca49359841
---

# apps/application_intelligence/context/job_normalizer.py

> Job Context Normalizer - normalizes extracted data to canonical schema. This module takes raw extraction results and normalizes them into the canonical JobContext schema with proper validation, deduplication, and cross-field consistency checks.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/job_normalizer.py` (sha256 `b19fa92630457d5b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/job_normalizer.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20607 bytes |
| Source sha256 | `b19fa92630457d5becefae8360dd9b89c0a343fcf2376067edcf90ca49359841` |

## Entry points

- `NormalizationResult` (public_class, line 36) — via `dataclass`
- `JobNormalizer` (public_class, line 43)
- `normalize_job_context` (public_function, line 492)

## Classes

- `NormalizationResult` (line 36) — Result of normalization with any issues found.
- `JobNormalizer` (line 43) — Normalizes raw extraction output to canonical JobContext schema.
  - methods: `__init__`, `normalize`, `_normalize_company`, `_normalize_title`, `_normalize_title_for_matching`, `_normalize_description`, `_normalize_section`, `_normalize_skills_list`, `_normalize_location`, `_normalize_experience`, `_normalize_technical`, `_normalize_skill_name`, `_normalize_education`, `_normalize_qualification`, `_normalize_legal`, `_normalize_compensation`, `_calculate_overall_confidence`, `_clean_text`, `_normalize_url`, `_convert_evidence_bundle`, `_convert_fact`

## Functions

- `normalize_job_context(job_context: JobContext, evidence_bundles: dict[str, EvidenceEvidenceBundle])` (line 492) — Convenience function to normalize a job context.

## Imports (first-party)

- [[apps__application_intelligence__context__evidence|apps/application_intelligence/context/evidence.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__context__init|apps/application_intelligence/context/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

