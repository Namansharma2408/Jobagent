---
kind: source-module
source_path: apps/observability/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: bd6630e556ca0d82cf1ffc2c52ae0144ed41846eacc872bd17f9711d88d043fa
---

# apps/observability/admin.py

> Admin registration for observability data.

Generated structural note. Source file is authoritative: `apps/observability/admin.py` (sha256 `bd6630e556ca0d82…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/admin.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1375 bytes |
| Source sha256 | `bd6630e556ca0d82cf1ffc2c52ae0144ed41846eacc872bd17f9711d88d043fa` |

## Entry points

- `LLMRunAdmin` (public_class, line 11) — via `admin.register(LLMRun)`
- `AuditLogAdmin` (public_class, line 35) — via `admin.register(AuditLog)`
- `SystemSettingAdmin` (public_class, line 49) — via `admin.register(SystemSetting)`

## Classes

- `LLMRunAdmin` (line 11) — inherits admin.ModelAdmin
  - methods: `has_add_permission`, `has_change_permission`
- `AuditLogAdmin` (line 35) — inherits admin.ModelAdmin
  - methods: `has_add_permission`, `has_change_permission`
- `SystemSettingAdmin` (line 49) — inherits admin.ModelAdmin

## Functions

- None.

## Imports (first-party)

- [[apps__observability__models|apps/observability/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

