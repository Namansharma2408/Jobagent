---
kind: source-module
source_path: apps/discovery/sources/engine.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 4e9b9ff03e7566f9c5a74d4c3731a15ea5eba7765365a9de380a7676d7be5493
---

# apps/discovery/sources/engine.py

> Discovery engine: SearchRequest -> sources -> providers -> SQLite. The engine knows NOTHING about Greenhouse/Lever/Ashby internals. It: 1. loads enabled sources from the source registry (``JobSource`` rows) 2. selects compatible ones (enabled, health, geography, provider availability, priority) via :mod:`apps.discovery.sources.registry` 3. groups work by provider implicitly (one provider instance…

Generated structural note. Source file is authoritative: `apps/discovery/sources/engine.py` (sha256 `4e9b9ff03e7566f9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/sources/engine.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 28355 bytes |
| Source sha256 | `4e9b9ff03e7566f9c5a74d4c3731a15ea5eba7765365a9de380a7676d7be5493` |

## Entry points

- `source_to_company` (public_function, line 76)
- `validate_report` (public_function, line 98)
- `DiscoveryEngine` (public_class, line 248)

## Classes

- `_Fetched` (line 233) — One source's fetch result (sequential or worker-thread produced).
  - methods: `__post_init__`
- `DiscoveryEngine` (line 248) — Source-driven discovery. One instance per run; stateless otherwise.
  - methods: `__init__`, `registry_names`, `execute`, `_describe_search`, `_provider_budget`, `_fetch_one`, `_fetch_concurrent`, `_notify_failing`, `_run_source`, `_accumulate_http`

## Functions

- `_now()` (line 72)
- `source_to_company(source: JobSource)` (line 76) — Adapt a registry source to the provider call shape.
- `_touch_run(run: DiscoveryRun, dry_run: bool, fields: list[str])` (line 87) — Persist run counters in WRITE mode; mutate in memory for dry-run. Dry-run performs zero database mutation: counters are still tracked on the (unsaved) run instance so reports stay consistent, but not…
- `validate_report(run: DiscoveryRun, report: dict[str, Any])` (line 98) — Assert internally consistent metric semantics. Raises AssertionError. Invariants (WRITE and DRY-RUN alike):: sum(jobs_found) == run.candidates sum(jobs_matched) <= sum(jobs_found) sum(jobs_persisted)…
- `_record_source_success(source: JobSource, strained: bool, stats: dict[str, Any] | None=None)` (line 142) — Mark a source healthy after a run. Returns the new health status.
- `_classify_fetch_error(exc: BaseException)` (line 172) — Reuse the existing retry matrix for provider fetch failures. ATS error types short-circuit the text matcher: configuration errors (bad board token) and authorization errors (no authorized interface /…
- `_record_source_failure(source: JobSource, *, error_class: ErrorClass | None=None)` (line 205) — Mark a source failure. Returns the new health status.

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `static_import`
- [[apps__notifications__sinks|apps/notifications/sinks.py]] — evidence: `static_import`
- [[apps__pacing__errors|apps/pacing/errors.py]] — evidence: `static_import`
- [[apps__pacing__metrics|apps/pacing/metrics.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__job_pipeline|apps/discovery/management/commands/job_pipeline.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__source_registry|apps/discovery/management/commands/source_registry.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

