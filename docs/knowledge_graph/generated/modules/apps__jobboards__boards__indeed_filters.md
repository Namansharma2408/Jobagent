---
kind: source-module
source_path: apps/jobboards/boards/indeed_filters.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 686aad6df8022fe5f396375997b24d5308889649db92f1b280988f323a13a16e
---

# apps/jobboards/boards/indeed_filters.py

> Typed, validated search filters for Indeed discovery. Only filters that are verified to be applied at the Indeed search-URL level are included here. Locally evaluated criteria (experience, skills, work authorization, posting freshness) live in the eligibility/scoring layer and must not be claimed as website-level filters.

Generated structural note. Source file is authoritative: `apps/jobboards/boards/indeed_filters.py` (sha256 `686aad6df8022fe5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/indeed_filters.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1399 bytes |
| Source sha256 | `686aad6df8022fe5f396375997b24d5308889649db92f1b280988f323a13a16e` |

## Entry points

- `IndeedSearchFilters` (public_class, line 16) — via `dataclass(frozen=True)`

## Classes

- `IndeedSearchFilters` (line 16)
  - methods: `__post_init__`, `to_search_url_params`, `from_iterable`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

