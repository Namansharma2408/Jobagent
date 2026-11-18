---
kind: source-module
source_path: apps/notifications/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: 8843221d88d14eb2abd3d85268bad967180475338ce39a0692d13ef21441bac0
---

# apps/notifications/admin.py

> Admin registration for notifications and HITL.

Generated structural note. Source file is authoritative: `apps/notifications/admin.py` (sha256 `8843221d88d14eb2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/admin.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6846 bytes |
| Source sha256 | `8843221d88d14eb2abd3d85268bad967180475338ce39a0692d13ef21441bac0` |

## Entry points

- `PendingUserQuestionAdmin` (public_class, line 16) — via `admin.register(PendingUserQuestion)`
- `TelegramBotIdentityAdmin` (public_class, line 233) — via `admin.register(TelegramBotIdentity)`
- `TelegramUpdateAdmin` (public_class, line 277) — via `admin.register(TelegramUpdate)`

## Classes

- `PendingUserQuestionAdmin` (line 16) — inherits admin.ModelAdmin — Primary operational Human-in-the-Loop interface. This is the page the user should normally visit when the agent requires an answer.
  - methods: `question_truncated`, `application_link`, `status_badge`, `mark_answered`, `mark_cancelled`
- `TelegramBotIdentityAdmin` (line 233) — inherits admin.ModelAdmin — Infrastructure/debug information. Hidden from normal Admin navigation.
  - methods: `has_module_permission`, `has_add_permission`
- `TelegramUpdateAdmin` (line 277) — inherits admin.ModelAdmin — Telegram webhook audit records. Hidden from normal Admin navigation.
  - methods: `has_module_permission`, `has_add_permission`

## Functions

- None.

## Imports (first-party)

- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

