---
kind: source-module
source_path: apps/forms/engine.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 982cfbbebcee089908aa84be542626e096ff84f665d9294e6e7590b3e88ec272
---

# apps/forms/engine.py

Generated structural note. Source file is authoritative: `apps/forms/engine.py` (sha256 `982cfbbebcee0899…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/engine.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3169 bytes |
| Source sha256 | `982cfbbebcee089908aa84be542626e096ff84f665d9294e6e7590b3e88ec272` |

## Entry points

- `EngineResult` (public_class, line 16) — via `dataclass`
- `FormEngine` (public_class, line 21)

## Classes

- `EngineResult` (line 16)
- `FormEngine` (line 21) — Public facade for the complete form engine.
  - methods: `__init__`, `set_scanner_hints`, `set_resolver_hints`, `process`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__phone|apps/forms/phone.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__form_adapter|apps/forms/form_adapter.py]] — evidence: `static_import`
- [[scripts__run_form_fixtures|scripts/run_form_fixtures.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

