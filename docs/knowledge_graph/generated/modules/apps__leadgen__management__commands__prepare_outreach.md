---
kind: source-module
source_path: apps/leadgen/management/commands/prepare_outreach.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 976143107c8d14f045fb9de9ac189ae67ba6a741b5dc8cee9aea6a1123df07e9
---

# apps/leadgen/management/commands/prepare_outreach.py

> Prepare individualized outreach drafts (never sends anything). python manage.py prepare_outreach --limit 50 python manage.py prepare_outreach --out data/leadgen_exports/outreach_drafts.json python manage.py prepare_outreach --verified-only --persona tier_a_direct_technical_hiring The command produces drafts for the operator to review and send manually through an authorized channel. There is no bu…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/prepare_outreach.py` (sha256 `976143107c8d14f0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/prepare_outreach.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4280 bytes |
| Source sha256 | `976143107c8d14f045fb9de9ac189ae67ba6a741b5dc8cee9aea6a1123df07e9` |

## Entry points

- `Command` (public_class, line 37)
- `prepare_outreach` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 37) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__outreach|apps/leadgen/outreach.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `name_heuristic`
- [[tests__test_outreach|tests/test_outreach.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

