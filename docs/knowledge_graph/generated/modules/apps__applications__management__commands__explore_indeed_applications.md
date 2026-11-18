---
kind: source-module
source_path: apps/applications/management/commands/explore_indeed_applications.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: f03ae3f2861bff91d77fb1848ab1a0d934dcbc08bd1c87630762b5e7038a04aa
---

# apps/applications/management/commands/explore_indeed_applications.py

> Explore Indeed application flows (instrumented dry run, never submits). Discovers real Indeed job listings with the **existing** Indeed board adapter, opens each application surface, inspects every reachable form, classifies every field against the question ontology, fills the fields the shared answer pipeline can resolve confidently, and writes the diagnostic artefacts. python manage.py explore_…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/explore_indeed_applications.py` (sha256 `f03ae3f2861bff91…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/explore_indeed_applications.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18962 bytes |
| Source sha256 | `f03ae3f2861bff91d77fb1848ab1a0d934dcbc08bd1c87630762b5e7038a04aa` |

## Entry points

- `Command` (public_class, line 187)
- `explore_indeed_applications` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 187) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_sandbox_knowledge`

## Functions

- `_page_session(*, headless: bool, attach_cdp: str)` (line 45) — Yield ``(context, page)`` from the configured browser route. Three routes, in order of preference: * ``--attach-cdp URL`` — drive the browser the operator opened. This is the only route that reaches…
- `_stored_candidates(limit: int)` (line 89) — Previously discovered Indeed listings (real job ids, real URLs).
- `_discover_candidates(*, context, page, profile: dict, search_config: dict, keyword: str, location: str, limit: int, headless: bool)` (line 127) — Produce real job listings with the existing Indeed board adapter.

## Imports (first-party)

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__indeed_report|apps/applications/exploration/indeed_report.py]] — evidence: `static_import`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `static_import`
- [[apps__applications__scoring__indeed_eligibility|apps/applications/scoring/indeed_eligibility.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__configs__services|apps/configs/services.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `static_import`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `static_import`

## Dependents

- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

