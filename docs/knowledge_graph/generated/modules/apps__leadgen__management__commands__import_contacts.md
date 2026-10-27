---
kind: source-module
source_path: apps/leadgen/management/commands/import_contacts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: d8a4cdae4dcbbb1395cad9f867a89f3f61a63e7443c6e6491590107cad005762
---

# apps/leadgen/management/commands/import_contacts.py

> Import contacts from an authorized source. Manual sources (CSV exports the operator is authorized to process):: python manage.py import_contacts --source csv_import --file data/exports/contacts.csv python manage.py import_contacts --source linkedin_export --file data/exports/sales_navigator.csv python manage.py import_contacts --source operator_store Web discovery (a bounded, resumable acquisitio…

Generated structural note. Source file is authoritative: `apps/leadgen/management/commands/import_contacts.py` (sha256 `d8a4cdae4dcbbb13…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/management/commands/import_contacts.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17750 bytes |
| Source sha256 | `d8a4cdae4dcbbb1395cad9f867a89f3f61a63e7443c6e6491590107cad005762` |

## Entry points

- `Command` (public_class, line 63)
- `import_contacts` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 63) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_import_file`, `_run_acquisition`, `_report`, `_run_api`

## Functions

- None.

## Imports (first-party)

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `static_import`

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

