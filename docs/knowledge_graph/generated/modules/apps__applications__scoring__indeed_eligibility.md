---
kind: source-module
source_path: apps/applications/scoring/indeed_eligibility.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 9d4c419868c6b1c8f8cf5bec689d55ce264b2c66ccf2674565c091dc96c549f6
---

# apps/applications/scoring/indeed_eligibility.py

> Local eligibility evaluation for Indeed jobs. This module evaluates evidence already present on a job card or listing. It never invents missing attributes and never treats unknown values as negative. Hard disqualifiers are kept separate from ranking scores.

Generated structural note. Source file is authoritative: `apps/applications/scoring/indeed_eligibility.py` (sha256 `9d4c419868c6b1c8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/scoring/indeed_eligibility.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4085 bytes |
| Source sha256 | `9d4c419868c6b1c8f8cf5bec689d55ce264b2c66ccf2674565c091dc96c549f6` |

## Entry points

- `EligibilityResult` (public_class, line 32) — via `dataclass`
- `evaluate` (public_function, line 45)

## Classes

- `EligibilityResult` (line 32)

## Functions

- `_text(job: Any, key: str)` (line 39)
- `evaluate(job: Any)` (line 45)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`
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

