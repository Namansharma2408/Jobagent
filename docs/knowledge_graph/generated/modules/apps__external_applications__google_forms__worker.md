---
kind: source-module
source_path: apps/external_applications/google_forms/worker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 2f5c444ee3aa53395b4243870071f9ba839b95c4473aa699f91624d5bb658161
---

# apps/external_applications/google_forms/worker.py

> Independent Google Forms worker. Polls the durable external-application queue, fills and submits forms in its own browser context, and records the outcome. The LinkedIn workflow never waits on this.

Generated structural note. Source file is authoritative: `apps/external_applications/google_forms/worker.py` (sha256 `2f5c444ee3aa5339…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/google_forms/worker.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10610 bytes |
| Source sha256 | `2f5c444ee3aa53395b4243870071f9ba839b95c4473aa699f91624d5bb658161` |

## Entry points

- `process_item` (public_function, line 58)
- `run_worker` (public_function, line 275)
- `run` (public_function, line 316)
- `run_once` (public_function, line 334)

## Classes

- None.

## Functions

- `_load_profile()` (line 32)
- `_metric_increment(name: str, value: int=1)` (line 40)
- `_metric_record(name: str, value: float)` (line 49)
- `process_item(page, item: ExternalApplication)` (line 58) — Process one claimed queue item with an open Playwright page.
- `_materialize_file_answers(fields: list[dict[str, Any]], resume)` (line 221)
- `_unresolved_raw(fields, resolved)` (line 233)
- `_is_retryable(exc: Exception)` (line 244)
- `_handle_error(item: ExternalApplication, exc: Exception)` (line 258)
- `run_worker(stop_event, index: int)` (line 275) — One worker thread: uses the MANDATORY Chrome profile.
- `_claim_one()` (line 312)
- `run(stop_event, workers: int | None=None)` (line 316) — Run the worker pool until stop_event is set.
- `run_once(workers: int | None=None)` (line 334) — Process all currently-claimable items once. Returns count handled.
- `_run_once_with_browser()` (line 340)

## Imports (first-party)

- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__external_applications__detector|apps/external_applications/detector.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__extractor|apps/external_applications/google_forms/extractor.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__resolver|apps/external_applications/google_forms/resolver.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__submitter|apps/external_applications/google_forms/submitter.py]] — evidence: `static_import`
- [[apps__external_applications__models|apps/external_applications/models.py]] — evidence: `static_import`
- [[apps__external_applications__queue|apps/external_applications/queue.py]] — evidence: `static_import`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__external_applications__management__commands__run_google_forms_worker|apps/external_applications/management/commands/run_google_forms_worker.py]] — evidence: `static_import`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `static_import`

## Related tests

- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

