---
kind: source-module
source_path: apps/forms/form_adapter.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 7064abe3fb560639d7baba84b573aef67edd4720c7845263cc451fd319d4cf20
---

# apps/forms/form_adapter.py

Generated structural note. Source file is authoritative: `apps/forms/form_adapter.py` (sha256 `7064abe3fb560639…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/form_adapter.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 547 bytes |
| Source sha256 | `7064abe3fb560639d7baba84b573aef67edd4720c7845263cc451fd319d4cf20` |

## Entry points

- `ApplicationFormAdapter` (public_class, line 6)

## Classes

- `ApplicationFormAdapter` (line 6) — Thin bridge for the existing application state machine.
  - methods: `__init__`, `process`

## Functions

- None.

## Imports (first-party)

- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

