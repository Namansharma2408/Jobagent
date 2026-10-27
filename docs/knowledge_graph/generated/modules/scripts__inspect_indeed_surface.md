---
kind: source-module
source_path: scripts/inspect_indeed_surface.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: de1ee356f1caa8e9ecb1c9210a96dce441706d6c66839bc8c94be4432a47969e
---

# scripts/inspect_indeed_surface.py

> Read-only inspection of the Indeed *application surface* of one listing. What this script does --------------------- It opens exactly one already-discovered Indeed listing in the operator's dedicated, visible Chrome profile and records what the page exposes **without interacting with it**: * the observed route transitions (requested URL -> landed URL), * the JSON-LD ``JobPosting`` structure the p…

Generated structural note. Source file is authoritative: `scripts/inspect_indeed_surface.py` (sha256 `de1ee356f1caa8e9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/inspect_indeed_surface.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 3161 bytes |
| Source sha256 | `de1ee356f1caa8e9ecb1c9210a96dce441706d6c66839bc8c94be4432a47969e` |

## Entry points

- `inspect` (public_function, line 51)
- `main` (public_function, line 70)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `inspect(job_id: str, url: str, *, headless: bool=False)` (line 51)
- `main(argv: list[str] | None=None)` (line 70)

## Imports (first-party)

- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

