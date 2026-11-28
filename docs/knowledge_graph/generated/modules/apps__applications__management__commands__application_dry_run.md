---
kind: source-module
source_path: apps/applications/management/commands/application_dry_run.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 7f18f2f0ff41a76613728cdd84bf84a2f86b7f3edd40f4848a5429c4b2fdca17
---

# apps/applications/management/commands/application_dry_run.py

> Application dry-run for one QUEUED job (Phase 14/15). Claims the job atomically, loads its application page in the EXISTING MAIN authenticated application profile (``data/browser_profile`` — no other profile is ever created or used), runs the existing FormScanner + knowledge/answer pipeline via :class:`FormEngine` (fill + validate), prints the structured report, then releases the claim back to QU…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/application_dry_run.py` (sha256 `7f18f2f0ff41a766…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/application_dry_run.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9106 bytes |
| Source sha256 | `7f18f2f0ff41a76613728cdd84bf84a2f86b7f3edd40f4848a5429c4b2fdca17` |

## Entry points

- `DryRunFieldReport` (public_class, line 39) — via `dataclass`
- `DryRunReport` (public_class, line 49) — via `dataclass`
- `run_application_dry_run` (public_function, line 102)
- `Command` (public_class, line 202)
- `application_dry_run` (management_command, line 1) — via `django.management`

## Classes

- `DryRunFieldReport` (line 39)
- `DryRunReport` (line 49)
  - methods: `render`
- `Command` (line 202) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- `run_application_dry_run(job: DiscoveredJob, *, profile: dict, page_factory, engine_factory=None, knowledge_path: str='config/knowledge.json', max_passes: int=5, state_before: str | None=None)` (line 102) — Execute the dry-run against ``job`` (already claimed by the caller). ``page_factory`` is a context manager yielding a Playwright ``page`` from the MAIN application profile. No secrets, cookies, token…
- `_main_profile_page()` (line 190) — Context manager yielding a page on the MANDATORY Chrome profile. Launching is delegated to ``apps.browser.manager`` so the configured mandatory browser profile is applied consistently. The manager al…

## Imports (first-party)

- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- apps/discovery/__init__.py — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `name_heuristic`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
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

