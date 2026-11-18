---
kind: source-module
source_path: apps/application_intelligence/context/job_classifier.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: b13d9d7844a0ca4fbaaebcec84dd96a3163a7964c634f10f5f982ddeced4ac38
---

# apps/application_intelligence/context/job_classifier.py

> Job Classifier - classifies jobs into families, seniority, and attributes. This module takes a normalized JobContext and produces a JobClassification with job attributes only. Candidate compatibility is a SEPARATE operation that takes both JobClassification and CandidateProfile.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/job_classifier.py` (sha256 `b13d9d7844a0ca4f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/job_classifier.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 41161 bytes |
| Source sha256 | `b13d9d7844a0ca4fbaaebcec84dd96a3163a7964c634f10f5f982ddeced4ac38` |

## Entry points

- `ClassificationResult` (public_class, line 27) — via `dataclass`
- `JobClassifier` (public_class, line 34)
- `CompatibilityResult` (public_class, line 551) — via `dataclass`
- `CandidateJobCompatibility` (public_class, line 565)
- `classify_job` (public_function, line 919)
- `assess_candidate_compatibility` (public_function, line 927)

## Classes

- `ClassificationResult` (line 27) — Result of job classification.
- `JobClassifier` (line 34) — Classifies jobs WITHOUT candidate profile dependency. Produces pure job classification: family, seniority, skills, work mode, etc. Candidate compatibility assessment is a separate step.
  - methods: `__init__`, `classify`, `_classify_job_family`, `_extract_specialization`, `_skill_category`, `_classify_seniority`, `_extract_domain`, `_format_experience_level`, `_assess_technical_level`, `_extract_geo_restrictions`, `_extract_eligibility_restrictions`, `_categorize_skills`, `_identify_disqualifiers`, `_identify_missing_info`, `_detect_test_job`, `_detect_placeholder`, `_detect_suspicious_indicators`, `_calculate_classification_confidence`
- `CompatibilityResult` (line 551) — Result of candidate-job compatibility assessment.
- `CandidateJobCompatibility` (line 565) — Assesses candidate-job compatibility using JobClassification and CandidateProfile. This is a SEPARATE operation from job classification. Requires both JobClassification and CandidateProfile.
  - methods: `__init__`, `_infer_candidate_seniority`, `assess`, `_calculate_role_relevance`, `_calculate_seniority_relevance`, `_check_employment_compatibility`, `_check_location_compatibility`, `_assess_country_eligibility`, `_identify_disqualifiers`, `_identify_missing_info`, `_calculate_confidence`

## Functions

- `classify_job(job_context: JobContext, candidate_profile: Any=None)` (line 919) — Classify job attributes only. candidate_profile is accepted for call compatibility.
- `assess_candidate_compatibility(job_classification: JobClassification, job_context: JobContext, candidate_profile: Any)` (line 927) — Convenience function to assess candidate-job compatibility.

## Imports (first-party)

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

