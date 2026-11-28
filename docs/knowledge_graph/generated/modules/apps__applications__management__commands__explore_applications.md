---
kind: source-module
source_path: apps/applications/management/commands/explore_applications.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 20823b1daf29bcd796679668b7941e238fcec63370e4f273c00e7ff66d448ffd
---

# apps/applications/management/commands/explore_applications.py

> Explore live ATS application flows (instrumented dry-run, never submits). Claims QUEUED jobs one at a time, explores the application page with :class:`ApplicationExplorer`, releases the claim back to QUEUED, and continues past per-flow failures:: python manage.py explore_applications --provider greenhouse --limit 10 python manage.py explore_applications --limit 10 # all providers Discovery filter…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/explore_applications.py` (sha256 `20823b1daf29bcd7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/explore_applications.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11438 bytes |
| Source sha256 | `20823b1daf29bcd796679668b7941e238fcec63370e4f273c00e7ff66d448ffd` |

## Entry points

- `Command` (public_class, line 75)
- `explore_applications` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 75) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_run_filter_experiments`, `_explore_provider`

## Functions

- `_main_profile_page_factory(*, headless: bool=True)` (line 56) — Return a page context manager backed by the mandatory browser manager.

## Imports (first-party)

- [[apps__applications__exploration__aggregate|apps/applications/exploration/aggregate.py]] — evidence: `static_import`
- [[apps__applications__exploration__artifacts|apps/applications/exploration/artifacts.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__exploration__selection|apps/applications/exploration/selection.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- apps/discovery/__init__.py — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

