---
kind: source-module
source_path: apps/application_intelligence/resume/jd_skills.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 5c3fb9d5c6039d964f5d49d28da3c3c237de9f534ad54e0030e5306d1403ff2d
---

# apps/application_intelligence/resume/jd_skills.py

> Deterministic job-description skill extraction and candidate fit scoring. Used by the resume tailoring path (``latex_tailor``) to decide whether a job is worth a tailored resume and what to put first. No LLM, no network: the existing ``jd_extractor`` blocked for up to 120 s on an Ollama call and still found only 2 required skills in a 2.6 kB posting. Skills are matched against a curated alias lex…

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/jd_skills.py` (sha256 `5c3fb9d5c6039d96…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/jd_skills.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14393 bytes |
| Source sha256 | `5c3fb9d5c6039d964f5d49d28da3c3c237de9f534ad54e0030e5306d1403ff2d` |

## Entry points

- `skills_in` (public_function, line 90)
- `canonical_skill` (public_function, line 107)
- `JobRequirements` (public_class, line 116) — via `dataclass`
- `extract_requirements` (public_function, line 135)
- `FitReport` (public_class, line 197) — via `dataclass`
- `score_fit` (public_function, line 212)

## Classes

- `JobRequirements` (line 116)
- `FitReport` (line 197)
  - methods: `as_dict`

## Functions

- `_alias_regex(alias: str)` (line 79)
- `skills_in(text: str, extra: Iterable[str]=())` (line 90) — Canonical skills mentioned in ``text`` (lexicon + extra names).
- `canonical_skill(name: str)` (line 107)
- `extract_requirements(jd_text: str, title: str='', extra_skills: Iterable[str]=())` (line 135) — Split a JD into required/preferred skills plus years and seniority.
- `score_fit(requirements: JobRequirements, candidate_skills: set[str], candidate_years: float | None)` (line 212) — 0..1 chance-of-shortlist proxy: skill coverage, years, seniority.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
- [[apps__applications__job_policy|apps/applications/job_policy.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `static_import`

## Related tests

- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

