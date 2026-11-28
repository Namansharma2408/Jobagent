---
kind: source-module
source_path: apps/application_intelligence/resume/jd_skills.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 8386be94c46bd6b877f47ab4d42c37e83eba8869c10239f75f9a6a17dde9d457
---

# apps/application_intelligence/resume/jd_skills.py

> Deterministic job-description skill extraction and candidate fit scoring. Used by the resume tailoring path (``latex_tailor``) to decide whether a job is worth a tailored resume and what to put first. No LLM, no network: the existing ``jd_extractor`` blocked for up to 120 s on an Ollama call and still found only 2 required skills in a 2.6 kB posting. Skills are matched against a curated alias lex…

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/jd_skills.py` (sha256 `8386be94c46bd6b8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/jd_skills.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13849 bytes |
| Source sha256 | `8386be94c46bd6b877f47ab4d42c37e83eba8869c10239f75f9a6a17dde9d457` |

## Entry points

- `skills_in` (public_function, line 90)
- `canonical_skill` (public_function, line 107)
- `JobRequirements` (public_class, line 116) — via `dataclass`
- `extract_requirements` (public_function, line 134)
- `FitReport` (public_class, line 191) — via `dataclass`
- `score_fit` (public_function, line 206)

## Classes

- `JobRequirements` (line 116)
- `FitReport` (line 191)
  - methods: `as_dict`

## Functions

- `_alias_regex(alias: str)` (line 79)
- `skills_in(text: str, extra: Iterable[str]=())` (line 90) — Canonical skills mentioned in ``text`` (lexicon + extra names).
- `canonical_skill(name: str)` (line 107)
- `extract_requirements(jd_text: str, title: str='', extra_skills: Iterable[str]=())` (line 134) — Split a JD into required/preferred skills plus years and seniority.
- `score_fit(requirements: JobRequirements, candidate_skills: set[str], candidate_years: float | None)` (line 206) — 0..1 chance-of-shortlist proxy: skill coverage, years, seniority.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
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

