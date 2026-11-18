---
kind: source-module
source_path: apps/discovery/ats/indeed.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 0dfd93a89aca02b0b1d49be5355be9ae8bcda9974d90222be710ebd50ece9ea3
---

# apps/discovery/ats/indeed.py

> Indeed discovery provider — deliberately fail-closed. Verified on 2026-10-17 against Indeed's own documentation and legal pages (see ``docs/indeed_integration.md`` for the full record): - There is **no authorized job-seeker search/job-listing API for this application**. Indeed's public Job Search (Publisher) API is legacy and no longer documented or available for new integrations (third-party rep…

Generated structural note. Source file is authoritative: `apps/discovery/ats/indeed.py` (sha256 `0dfd93a89aca02b0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/indeed.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4852 bytes |
| Source sha256 | `0dfd93a89aca02b0b1d49be5355be9ae8bcda9974d90222be710ebd50ece9ea3` |

## Entry points

- `IndeedProvider` (public_class, line 71) — via `register_ats_provider('indeed')`
- `IndeedProvider` (registered, line 71) — via `register_ats_provider('indeed')`

## Classes

- `IndeedProvider` (line 71) — inherits ATSProvider — Fail-closed Indeed boundary (no network, no scraping).
  - methods: `discover_jobs`, `normalize_posting`

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__ats_discover|apps/discovery/management/commands/ats_discover.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

