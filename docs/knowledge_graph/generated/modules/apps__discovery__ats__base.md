---
kind: source-module
source_path: apps/discovery/ats/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 243daae67ba33ab106a11ef7a6283b6bf3abf2750bc54c1999159812f6a61f97
---

# apps/discovery/ats/base.py

> ATS provider abstraction + registry. Providers fetch published jobs over plain HTTP and normalize them into the EXISTING :class:`apps.discovery.providers.base.NormalizedJob` model — no second job schema. The discovery worker depends on this interface, never on concrete providers, so adding ``workday``/``workable`` later is just: implement, test, register.

Generated structural note. Source file is authoritative: `apps/discovery/ats/base.py` (sha256 `243daae67ba33ab1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/base.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8750 bytes |
| Source sha256 | `243daae67ba33ab106a11ef7a6283b6bf3abf2750bc54c1999159812f6a61f97` |

## Entry points

- `ATSProvider` (public_class, line 29)
- `ATSProviderRegistry` (public_class, line 187)
- `get_ats_registry` (public_function, line 228)
- `register_ats_provider` (public_function, line 232)

## Classes

- `ATSProvider` (line 29) — inherits ABC — One ATS platform (greenhouse / lever / ashby / ...).
  - methods: `__init__`, `discover_jobs`, `normalize_posting`, `_provider_policy`, `_wait_for_slot`, `_check_circuit`, `_record_success`, `_record_failure`, `_sleep_s`, `_backoff_s`, `fetch_with_retry`, `metrics_snapshot`
- `ATSProviderRegistry` (line 187) — Name -> provider factory. No if/elif chains at call sites.
  - methods: `__init__`, `register`, `provider`, `get`, `names`

## Functions

- `get_ats_registry()` (line 228)
- `register_ats_provider(name: str)` (line 232) — Decorator: ``@register_ats_provider("greenhouse")``.
- `_parse_retry_after_seconds(value: object)` (line 242)

## Imports (first-party)

- [[apps__discovery__ats__http|apps/discovery/ats/http.py]] — evidence: `static_import`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `static_import`
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `static_import`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `static_import`
- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__ats__registry|apps/discovery/ats/registry.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__ats_discover|apps/discovery/management/commands/ats_discover.py]] — evidence: `static_import`
- [[apps__discovery__sources__capabilities|apps/discovery/sources/capabilities.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `static_import`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `static_import`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `test_reference`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `test_reference`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `test_reference`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `test_reference`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

