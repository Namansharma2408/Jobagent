---
kind: source-module
source_path: apps/applications/management/commands/approval_ledger.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 1f0f022583de9cb444605a23789627f80d251de9a812d3c69a3998597a8afe77
---

# apps/applications/management/commands/approval_ledger.py

> Audit and remediate the per-job approval ledger. The ledger (``data/review_approvals.jsonl``) is a **safety artifact**: an approval in it authorises exactly one real submission. Everything in this command is therefore explicit: ``audit`` (default, read-only) Report every record, which job ids are currently approved, and which approvals look like test artifacts. Never writes. ``revoke`` Append a *…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/approval_ledger.py` (sha256 `1f0f022583de9cb4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/approval_ledger.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7543 bytes |
| Source sha256 | `1f0f022583de9cb444605a23789627f80d251de9a812d3c69a3998597a8afe77` |

## Entry points

- `Command` (public_class, line 52)
- `approval_ledger` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 52) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_audit`, `_revoke`, `_prune`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

