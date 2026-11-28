---
kind: source-module
source_path: apps/wellfound_dom/job_context.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 68a05d8ee3cc768ee089c8ebe741f682fd1e3cc11f496b5ed2a53cddd5a10a16
---

# apps/wellfound_dom/job_context.py

> Canonical job-context extraction for the Wellfound DOM pipeline. Single source of truth used by eligibility checks, answer generation, and reporting. Replaces ad-hoc ``job["description"]`` strings (which previously carried sidebar/boilerplate text) with a typed object carrying provenance, completeness, and quality diagnostics. Upstream-cause fix (not regex cleanup): contamination entered because…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/job_context.py` (sha256 `68a05d8ee3cc768e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/job_context.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12373 bytes |
| Source sha256 | `68a05d8ee3cc768ee089c8ebe741f682fd1e3cc11f496b5ed2a53cddd5a10a16` |

## Entry points

- `JobContext` (public_class, line 30) — via `dataclass`
- `split_jd_and_company` (public_function, line 141)
- `build_job_context` (public_function, line 169)
- `check_context_quality` (public_function, line 226)

## Classes

- `JobContext` (line 30) — Canonical, validated view of one job posting.
  - methods: `to_job_dict`

## Functions

- `_clean(text: str)` (line 132)
- `_truncate(text: str, limit: int=20000)` (line 136)
- `split_jd_and_company(sections: list[dict[str, str]])` (line 141) — Split ordered ``{heading, body}`` sections into (jd, company_info). Sections at/after a STOP heading are company chrome / recommendations and never join the JD. Pure-structure split — no keyword fabr…
- `build_job_context(*, canonical_url: str='', job_id: str='', title: str='', company: str='', jd_text: str='', company_text: str='', location: str='', employment_type: str='', compensation: str='', extraction_scope: str='')` (line 169) — Assemble a canonical context with provenance and completeness.
- `check_context_quality(ctx: JobContext)` (line 226) — Validate a canonical context. Returns (verdict, diagnostics). - REJECT: card fragments, nav/recommendation text, duplicated blocks. - REVIEW_REQUIRED: truncation, UI-heavy text, title/company mismatc…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]] — evidence: `static_import`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `static_import`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `test_reference`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

