---
kind: source-module
source_path: apps/discovery/ats/worker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 34184e3f8f6c9e8c860e10854acd54d8d0c68b4516d4c8735a992d8366c3545f
---

# apps/discovery/ats/worker.py

> ATS discovery worker: company -> provider -> persist -> filter/score. Pipeline per company (browser-free for greenhouse/lever/ashby):: provider = registry.get(company.ats_provider) jobs = provider.discover_jobs(company.name, company.ats_identifier) upsert (dedup) -> filter -> score -> QUEUED / DISCOVERED / FILTERED State contract (existing ``ApplicationState`` — there is no ``READY_TO_APPLY`` lit…

Generated structural note. Source file is authoritative: `apps/discovery/ats/worker.py` (sha256 `34184e3f8f6c9e8c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/worker.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24057 bytes |
| Source sha256 | `34184e3f8f6c9e8c860e10854acd54d8d0c68b4516d4c8735a992d8366c3545f` |

## Entry points

- `upsert_job` (public_function, line 115)
- `link_cross_source_duplicates` (public_function, line 340)
- `mark_stale_jobs` (public_function, line 394)
- `run_ats_discovery` (public_function, line 471)

## Classes

- None.

## Functions

- `_now()` (line 79)
- `_trace_metadata(normalized: Any, company: ATSCompany)` (line 83) — Small, traceable source_metadata for every ATS job.
- `upsert_job(normalized: Any, company: ATSCompany, *, run_id: str='')` (line 115) — Insert or refresh one normalized job. Returns (job, created).
- `_transition_if_legal(job: DiscoveredJob, target: str, *, where: str)` (line 235) — Move ``job`` to ``target`` only via a legal, atomic transition. Returns True when the job ends in ``target`` (already there or newly moved). Returns False when the transition is illegal per the ``App…
- `_apply_filter_and_score(job: DiscoveredJob, normalized: Any, *, keywords: tuple[str, ...], filter_config: FilterConfig, threshold: float, metrics: ATSMetrics, run: DiscoveryRun | None, promote: bool=True)` (line 275) — Score a mutable job; return queued|held|filtered|scored|owned.
- `_normalize_company(name: str | None)` (line 336)
- `link_cross_source_duplicates(job: DiscoveredJob)` (line 340) — Record a conservative cross-source duplicate link (never merge). A different provider exposing the *same canonical URL* is (almost) certainly the same real-world posting reached through another chann…
- `mark_stale_jobs(*, provider: str, identifier: str, seen_ids: set[int], grace_hours: float)` (line 394) — Flag postings of one source that vanished from the provider feed. Jobs attributed to ``(provider, identifier)`` whose ``last_seen_at`` is older than ``grace_hours`` get ``source_metadata["source_stat…
- `_record_provenance(job: DiscoveredJob, normalized: Any, *, run_id: str, provider: str, source_id: int | None=None)` (line 440)
- `run_ats_discovery(companies: list[ATSCompany], *, registry: ATSProviderRegistry | None=None, filter_config: FilterConfig | None=None, threshold: float | None=None, keywords: tuple[str, ...]=(), max_companies: int | None=None)` (line 471) — Discover jobs for ``companies``. Provider failures never propagate. Returns (run, per_provider_metrics). Sequential by design: per-provider token buckets already bound the request rate, and serial ex…
- `_mark_company_discovered(company: ATSCompany)` (line 636) — Refresh ``last_discovered_at`` for DB-backed companies. Best-effort.

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `static_import`
- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__scoring|apps/discovery/scoring.py]] — evidence: `static_import`
- [[apps__pacing__metrics|apps/pacing/metrics.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__ats_discover|apps/discovery/management/commands/ats_discover.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

