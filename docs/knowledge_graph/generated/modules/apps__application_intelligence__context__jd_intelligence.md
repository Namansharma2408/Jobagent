---
kind: source-module
source_path: apps/application_intelligence/context/jd_intelligence.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: a7f9c0c29dc774d66fcc8f09530d1f423d521117c6b1a045b1ec920cd1d044d9
---

# apps/application_intelligence/context/jd_intelligence.py

> JD Intelligence Engine — Detailed Job Description Analysis for Resume Generation. This module extends the existing JD extraction with deep analysis capabilities: - Requirement classification (mandatory/preferred/bonus/responsibility/behavioral/domain) - Priority assignment based on explicit wording, repetition, position - Keyword extraction for ATS optimization - Structured output validated with…

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/jd_intelligence.py` (sha256 `a7f9c0c29dc774d6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/jd_intelligence.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 22432 bytes |
| Source sha256 | `a7f9c0c29dc774d66fcc8f09530d1f423d521117c6b1a045b1ec920cd1d044d9` |

## Entry points

- `JDIntelligenceEngine` (public_class, line 28)
- `analyze_job_description` (public_function, line 479)

## Classes

- `JDIntelligenceEngine` (line 28) — Deep job description analysis for resume tailoring.
  - methods: `__init__`, `analyze`, `_analyze_requirements`, `_assess_skill_priority`, `_extract_keywords`, `_categorize_technologies`, `_extract_behavioral_requirements`, `_extract_domain_requirements`, `_extract_responsibility_requirements`, `_find_section`, `_assess_responsibility_priority`, `_extract_bullet_keywords`, `_parse_responsibilities`

## Functions

- `analyze_job_description(raw_text: str, job_id: str='', title: str='', company_name: str='', source_url: str='', enable_llm: bool=False)` (line 479) — Convenience function to analyze a job description. LLM extraction is opt-in (repository policy): with Ollama reachable but slow it blocked for the full 120 s timeout before falling back.

## Imports (first-party)

- [[apps__application_intelligence__context__jd_extractor|apps/application_intelligence/context/jd_extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__management__commands__analyze_job|apps/candidate_intelligence/management/commands/analyze_job.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__generate_tailored_resume|apps/candidate_intelligence/management/commands/generate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__regenerate_tailored_resume|apps/candidate_intelligence/management/commands/regenerate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__resume_generation_report|apps/candidate_intelligence/management/commands/resume_generation_report.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

