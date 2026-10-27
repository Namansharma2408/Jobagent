---
kind: source-module
source_path: apps/leadgen/management/commands/export_contacts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 41f0c50598d3f148b204fdef7025dae025338c964ba7c7d4732ef9c86edeed72
---

# apps/leadgen/management/commands/export_contacts.py

> Export contacts (CSV + XLSX) with the supported filters. python manage.py export_contacts python manage.py export_contacts --country Germany --persona tier_a_direct_technical_hiring python manage.py export_contacts --min-lead-score 70 --min-employees 50 --max-employees 5000 python manage.py export_contacts --companies --review-queue --report --output-dir data/leadgen_exports By default the primar…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/export_contacts.py` (sha256 `41f0c50598d3f148…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/export_contacts.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7763 bytes |
| Source sha256 | `41f0c50598d3f148b204fdef7025dae025338c964ba7c7d4732ef9c86edeed72` |

## Entry points

- `Command` (public_class, line 34)
- `export_contacts` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 34) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

