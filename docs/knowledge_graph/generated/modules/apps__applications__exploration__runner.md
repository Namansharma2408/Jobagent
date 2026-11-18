---
kind: source-module
source_path: apps/applications/exploration/runner.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: d72ff87bfb1b577d4df9863889faf8aef9aac04d5783bf575e6288c29386c37b
---

# apps/applications/exploration/runner.py

> ApplicationExplorer: navigate -> reveal -> inspect -> scan -> fill -> validate. Reuses FormScanner / FormEngine / answering-policy. Read-only: fills form controls in the live page (test/approved profile data, never submitted) and stops at READY_FOR_SUBMISSION with ``submitted=False``. There is no submit path in this module.

Generated structural note. Source file is authoritative: `apps/applications/exploration/runner.py` (sha256 `d72ff87bfb1b577d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/runner.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 38237 bytes |
| Source sha256 | `d72ff87bfb1b577d4df9863889faf8aef9aac04d5783bf575e6288c29386c37b` |

## Entry points

- `DocumentScopeScanner` (public_class, line 37)
- `FlowResult` (public_class, line 59) — via `dataclass`
- `ApplicationExplorer` (public_class, line 116)

## Classes

- `DocumentScopeScanner` (line 37) — Legacy alias kept for backward compatibility. The dialog-blind fallback now lives inside the shared production ``FormScanner`` (``_bulk_extract`` falls back to document scope when the dialog-scoped e…
  - methods: `__init__`, `scan`
- `FlowResult` (line 59)
  - methods: `to_dict`
- `ApplicationExplorer` (line 116) — Instrumented dry-run explorer over one live application URL.
  - methods: `__init__`, `explore`, `_navigate`, `_recon_initial`, `_reveal`, `_scan_fill_steps`, `_finalize`, `_write_artifacts`, `_ontology_rows`, `_quick_scan`, `_upload_inventory`, `_host_sequence`, `_safe_url`, `_traceback`

## Functions

- None.

## Imports (first-party)

- apps/applications/exploration/__init__.py — evidence: `static_import`
- [[apps__applications__exploration__artifacts|apps/applications/exploration/artifacts.py]] — evidence: `static_import`
- [[apps__applications__exploration__failures|apps/applications/exploration/failures.py]] — evidence: `static_import`
- [[apps__applications__exploration__redact|apps/applications/exploration/redact.py]] — evidence: `static_import`
- [[apps__applications__exploration__reveal|apps/applications/exploration/reveal.py]] — evidence: `static_import`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `static_import`
- [[apps__applications__exploration__schema|apps/applications/exploration/schema.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

