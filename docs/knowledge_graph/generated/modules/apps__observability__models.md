---
kind: source-module
source_path: apps/observability/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 1b380334b778bde6e2958c45af542e98e4324a903ba18b8642b8b02cc801fdd1
---

# apps/observability/models.py

> Observability models: LLM runs, audit log, system settings.

Generated structural note. Source file is authoritative: `apps/observability/models.py` (sha256 `1b380334b778bde6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/models.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2505 bytes |
| Source sha256 | `1b380334b778bde6e2958c45af542e98e4324a903ba18b8642b8b02cc801fdd1` |

## Entry points

- `LLMRun` (public_class, line 8)
- `AuditLog` (public_class, line 39)
- `SystemSetting` (public_class, line 60)

## Classes

- `LLMRun` (line 8) — inherits models.Model
  - methods: `__str__`
- `AuditLog` (line 39) — inherits models.Model
  - methods: `__str__`
- `SystemSetting` (line 60) — inherits models.Model
  - methods: `__str__`

## Functions

- None.

## Data model

- `LLMRun` — django model, table `llm_runs`
- `AuditLog` — django model, table `audit_log`
- `SystemSetting` — django model, table `system_settings`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__observability__admin|apps/observability/admin.py]] — evidence: `static_import`
- [[tests__django_db_fixture|tests/django_db_fixture.py]] — evidence: `static_import`
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `static_import`

## Related tests

- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

