---
kind: source-module
source_path: apps/applications/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 55295d6a681e1a0dc62056212b48df6dbed0086f33fa89d4622a9c7aafcffdab
---

# apps/applications/admin.py

> Admin registration for applications.

Generated structural note. Source file is authoritative: `apps/applications/admin.py` (sha256 `55295d6a681e1a0d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/admin.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2582 bytes |
| Source sha256 | `55295d6a681e1a0dc62056212b48df6dbed0086f33fa89d4622a9c7aafcffdab` |

## Entry points

- `ApplicationQuestionInline` (public_class, line 10)
- `ApplicationAdmin` (public_class, line 17) — via `admin.register(Application)`
- `ApplicationQuestionAdmin` (public_class, line 57) — via `admin.register(ApplicationQuestion)`
- `UserQuestionAdmin` (public_class, line 101) — via `admin.register(UserQuestion)`

## Classes

- `ApplicationQuestionInline` (line 10) — inherits admin.TabularInline
- `ApplicationAdmin` (line 17) — inherits admin.ModelAdmin
- `ApplicationQuestionAdmin` (line 57) — inherits admin.ModelAdmin — Application questions are normally viewed through an Application. Keep the admin registration available for direct debugging, but hide the model from the main Admin navigation.
  - methods: `has_module_permission`, `has_add_permission`
- `UserQuestionAdmin` (line 101) — inherits admin.ModelAdmin — Internal user-question records. Operational HITL should use PendingUserQuestion instead, so this model is intentionally hidden from the main Admin navigation.
  - methods: `has_module_permission`, `has_add_permission`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

