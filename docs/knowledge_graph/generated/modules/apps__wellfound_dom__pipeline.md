---
kind: source-module
source_path: apps/wellfound_dom/pipeline.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 51a24578e02e5e97bf9b6715d3651e77fe1d824c4512dee4d0289de3e85714e0
---

# apps/wellfound_dom/pipeline.py

> Saved Wellfound DOM -> pipeline-ready job dictionaries. Bridges :mod:`apps.wellfound_dom.dom_parser` (BeautifulSoup parsing of the saved listing/detail HTML) to :class:`apps.wellfound_dom.orchestrator.WellfoundBulkRun` and :func:`apps.wellfound_dom.guardrails.evaluate_job_fit` (which expect orchestrator-style job mappings). Responsibilities: - Parse listing HTML and deduplicate listings (parser a…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/pipeline.py` (sha256 `51a24578e02e5e97…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/pipeline.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15068 bytes |
| Source sha256 | `51a24578e02e5e97bf9b6715d3651e77fe1d824c4512dee4d0289de3e85714e0` |

## Entry points

- `description_completeness` (public_function, line 71)
- `build_job_dicts` (public_function, line 158)
- `load_details` (public_function, line 255)
- `build_jobs_from_files` (public_function, line 268)
- `partition_eligible` (public_function, line 292)
- `generate_answers_for_jobs` (public_function, line 339)

## Classes

- None.

## Functions

- `_salary_bounds(salary_text: str)` (line 53) — Return (min, max) annualized USD amounts parsed from a salary string.
- `description_completeness(description: str)` (line 71)
- `_people_records(detail: DetailData | None, company: str, job_id: str)` (line 80) — Extract outreach-queue records for one job (discovery only).
- `_canonical_url_from_job_id(job_id: str)` (line 111) — Derive a canonical Wellfound URL from a job id.
- `_detail_for(details: dict[str, DetailData], job_id: str, canonical_url: str | None=None)` (line 116) — Look up a detail page using priority-ordered matching. Priority: 1. Exact normalized canonical URL. 2. Exact external job ID when both identifiers belong to the same namespace (prefix match). 3. Anot…
- `build_job_dicts(listings: Sequence[RawListing | dict], *, keywords: Iterable[str]=(), details_by_job_id: dict[str, DetailData] | None=None, usd_to_inr: float=DEFAULT_USD_TO_INR)` (line 158) — Translate parsed listings into orchestrator-ready job dicts. Returns ``(jobs, stats)`` where stats counts descriptions attached (complete/partial) and jobs left unavailable.
- `load_details(detail_paths: Sequence[str | Path])` (line 255) — Parse saved detail pages, keyed by their job id (best effort).
- `build_jobs_from_files(listings_path: str | Path, detail_paths: Sequence[str | Path] | None=None, *, keywords: Iterable[str]=(), limit: int | None=None, usd_to_inr: float=DEFAULT_USD_TO_INR)` (line 268) — Full file-backed bridge used by the CLI and the standalone script.
- `partition_eligible(jobs: Sequence[dict[str, Any]], *, allow_partial: bool=False)` (line 292) — Split jobs into (eligible, unmatched_ids). ``unmatched_ids`` are jobs whose detail description could not be matched (snippet-only). Eligibility uses :func:`apps.wellfound_dom.guardrails.evaluate_job_…
- `_question_text(entry: Any)` (line 323) — Extract the question text from a parsed question mapping. The detail parser emits ``prompt``; some harvesters emit ``question``, ``text`` or ``label``. Anything else yields "" (skipped).
- `generate_answers_for_jobs(jobs: Sequence[dict[str, Any]], *, llm_provider: Any | None=None, char_limit: int=1000)` (line 339) — Generate grounded answers for each job's application questions. Answers are stored under ``source_metadata["answers"]`` with provenance (question, source, evidence refs, validation). Questions that c…

## Imports (first-party)

- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[apps__wellfound_dom__dom_parser|apps/wellfound_dom/dom_parser.py]] — evidence: `static_import`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `static_import`
- [[apps__wellfound_dom__linkedin_extract|apps/wellfound_dom/linkedin_extract.py]] — evidence: `static_import`
- [[apps__wellfound_dom__normalizer|apps/wellfound_dom/normalizer.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[scripts__wellfound_dom_run|scripts/wellfound_dom_run.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `static_import`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `test_reference`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

