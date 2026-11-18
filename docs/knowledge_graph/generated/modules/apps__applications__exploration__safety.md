---
kind: source-module
source_path: apps/applications/exploration/safety.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: b4f7bd57e420072e5ed455a2877b32e044a37443d95c1a482540814e4c713bf7
---

# apps/applications/exploration/safety.py

> Exploration safety guard — make a browser structurally unable to submit. The exploration is a **dry run**. This module is the enforcement point for that promise. It has three independent layers, so a failure in any one of them still leaves the other two in place: 1. **Click guard** — a control whose label matches a final-submit pattern is never returned as a click target and is never clicked. 2.…

Generated structural note. Source file is authoritative: `apps/applications/exploration/safety.py` (sha256 `b4f7bd57e420072e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/safety.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16292 bytes |
| Source sha256 | `b4f7bd57e420072e5ed455a2877b32e044a37443d95c1a482540814e4c713bf7` |

## Entry points

- `NoSubmitGuard` (public_class, line 138)

## Classes

- `NoSubmitGuard` (line 138) — Enforce the no-submission boundary on one browser context. Usage:: guard = NoSubmitGuard() guard.install_context(context) # transport guard guard.install_page(page) # script guard + click guard ... g…
  - methods: `__init__`, `install_context`, `install_page`, `install_page_script_only`, `uninstall`, `_route`, `_continue`, `is_final_submit`, `safe_click`, `dispatch_click`, `collect_page_evidence`, `_evidence_pages`, `_collect_from`, `evidence`, `submission_was_possible`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__exploration__redact|apps/applications/exploration/redact.py]] — evidence: `static_import`
- [[apps__applications__exploration__reveal|apps/applications/exploration/reveal.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

