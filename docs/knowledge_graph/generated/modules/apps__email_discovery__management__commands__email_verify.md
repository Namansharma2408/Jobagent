---
kind: source-module
source_path: apps/email_discovery/management/commands/email_verify.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 2bb28b40e458df0206964c257063c519ac6dbc439a2b7e422ad13184acc33ec8
---

# apps/email_discovery/management/commands/email_verify.py

> Management command for email verification.

Generated structural note. Source file is authoritative: `apps/email_discovery/management/commands/email_verify.py` (sha256 `2bb28b40e458df02…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/management/commands/email_verify.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5721 bytes |
| Source sha256 | `2bb28b40e458df0206964c257063c519ac6dbc439a2b7e422ad13184acc33ec8` |

## Entry points

- `Command` (public_class, line 14)
- `email_verify` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 14) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_get_candidate_by_id`, `_get_candidates_for_contact`, `_get_unverified_candidates`, `_verify_candidates`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__init|apps/email_discovery/providers/__init__.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

