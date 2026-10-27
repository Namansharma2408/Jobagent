---
kind: source-module
source_path: apps/wellfound_dom/guardrails.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 2c8de56312b9109fe554234b79c711cb17bf947453e217b7fc90a384cf7bb263
---

# apps/wellfound_dom/guardrails.py

> Good-jobs-only guardrails for Wellfound DOM jobs. Wraps the shared discovery primitives: - :class:`apps.discovery.filtering.FilterConfig` / :func:`apps.discovery.filtering.evaluate_filters` - :func:`apps.discovery.scoring.score_job` - :func:`apps.jobboards.remote_filter.check_job_remote` - ``config/search_config.json`` (salary floor, keywords, remote-only flag) Candidate profile (hard-coded polic…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/guardrails.py` (sha256 `2c8de56312b9109f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/guardrails.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24614 bytes |
| Source sha256 | `2c8de56312b9109fe554234b79c711cb17bf947453e217b7fc90a384cf7bb263` |

## Entry points

- `FitDecision` (public_class, line 176) — via `dataclass`
- `sponsorship_evidence` (public_function, line 195)
- `experience_evidence` (public_function, line 206)
- `load_search_config` (public_function, line 218)
- `evaluate_job_fit` (public_function, line 427)

## Classes

- `FitDecision` (line 176) — Outcome of :func:`evaluate_job_fit`.

## Functions

- `_match_context(haystack: str, start: int, end: int, window: int=120)` (line 191)
- `sponsorship_evidence(text: str, window: int=120)` (line 195) — Return every sponsorship-gate trigger with surrounding context.
- `experience_evidence(text: str, window: int=80)` (line 206) — Return (max YoE demand, matched substrings with context).
- `load_search_config(override: dict[str, Any] | None=None, path: str | Path | None=None)` (line 218) — Load ``config/search_config.json`` with safe defaults.
- `_get(obj: Any, name: str, default: Any=None)` (line 232)
- `_str(obj: Any, name: str)` (line 238)
- `_extract_max_yoe(text: str)` (line 243) — Return the largest years-of-experience demand found, if any.
- `_has_senior_title(title: str)` (line 256) — Return the matched senior token, or None.
- `_is_junior_title(title: str)` (line 268)
- `_is_founding_title(title: str)` (line 272)
- `_norm_employment(value: str)` (line 276)
- `_india_eligible(title: str, location: str, full_text: str)` (line 280) — India-eligibility: remote/everywhere/India/Asia allowed; US-only rejected.
- `_as_scorable(job: Any)` (line 310) — Adapt dict-style jobs to the attribute access ``score_job`` needs.
- `_keyword_relevance(title: str, keywords: tuple[str, ...])` (line 330) — Fraction in [0, 1] of how well ``title`` matches the configured keywords. Full-phrase hits score 1.0; otherwise the keyword's significant tokens (len > 3) are compared against the title tokens, becau…
- `_dom_fit_score(normalized_job: Any, jd: str, keywords: tuple[str, ...])` (line 358) — Fit score in [0, 100] tuned for sparse Wellfound DOM listings. ``apps.discovery.scoring.score_job`` assumes full descriptions, so it under-scores card-only listings (no salary/skills/description bonu…
- `evaluate_job_fit(normalized_job: Any, jd_text: str | None=None, *, search_config: dict[str, Any] | None=None, search_config_path: str | Path | None=None, allow_partial: bool=False, min_salary: float | None=None, keywords: tuple[str, ...]=(), score_threshold: float=0.0)` (line 427) — Decide whether a normalized Wellfound job is worth pursuing. Args: normalized_job: :class:`NormalizedJob` (or mapping) with title, company, description, location, employment_type, salary_*, etc. jd_t…

## Imports (first-party)

- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`

## Dependents

- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`
- [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `static_import`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `static_import`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `test_reference`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `test_reference`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

