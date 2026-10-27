---
kind: source-module
source_path: apps/leadgen/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 07430e04c5f31ce08a5a45ffa51f9842a9d3c0cce4c6297a0dcde4de1b35b374
---

# apps/leadgen/models.py

> Relational schema for the hiring-manager discovery system. Three record families: ``Company`` One row per employer. Carries the size evidence (exact count or reported band), the industry, the parent/subsidiary relation and the verification state of the company itself. ``Contact`` One row per discovered person. Carries the persona classification, the hiring evidence, the lead score, the outreach w…

Generated structural note. Source file is authoritative: `apps/leadgen/models.py` (sha256 `07430e04c5f31ce0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/models.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 21647 bytes |
| Source sha256 | `07430e04c5f31ce08a5a45ffa51f9842a9d3c0cce4c6297a0dcde4de1b35b374` |

## Entry points

- `Company` (public_class, line 110)
- `ContactQuerySet` (public_class, line 166)
- `Contact` (public_class, line 227)
- `ContactSourceRecord` (public_class, line 367)
- `SearchQueryRecord` (public_class, line 401)
- `DiscoveryLedgerEntry` (public_class, line 444)
- `ReviewItem` (public_class, line 490)

## Classes

- `Company` (line 110) — inherits models.Model — An employer that a contact is associated with.
  - methods: `__str__`
- `ContactQuerySet` (line 166) — inherits models.QuerySet — Query helpers for the contact table. ``eligible()`` is the SQL translation of :attr:`Contact.is_eligible`. Both must agree: the property is used for single rows, the queryset for bulk work (exports,…
  - methods: `eligible`
- `Contact` (line 227) — inherits models.Model — A discovered hiring decision-maker or technical recruiter.
  - methods: `__str__`, `is_eligible`
- `ContactSourceRecord` (line 367) — inherits models.Model — Provenance for one sighting of a contact by one source.
  - methods: `__str__`
- `SearchQueryRecord` (line 401) — inherits models.Model — Registry entry for one planned search query.
  - methods: `__str__`
- `DiscoveryLedgerEntry` (line 444) — inherits models.Model — One execution of a query: counts, errors, checkpoint.
  - methods: `__str__`
- `ReviewItem` (line 490) — inherits models.Model — A record that needs a human decision before it is usable.
  - methods: `__str__`

## Functions

- `_uuid()` (line 106)

## Data model

- `Company` — django model, table `leadgen_companies`
- `Contact` — django model, table `leadgen_contacts`
- `ContactSourceRecord` — django model, table `leadgen_contact_sources`
- `SearchQueryRecord` — django model, table `leadgen_search_queries`
- `DiscoveryLedgerEntry` — django model, table `leadgen_discovery_ledger`
- `ReviewItem` — django model, table `leadgen_review_items`

## Imports (first-party)

- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__admin|apps/leadgen/admin.py]] — evidence: `static_import`
- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__deduplicate_contacts|apps/leadgen/management/commands/deduplicate_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__export_contacts|apps/leadgen/management/commands/export_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__export_review_queue|apps/leadgen/management/commands/export_review_queue.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__prepare_outreach|apps/leadgen/management/commands/prepare_outreach.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__score_contacts|apps/leadgen/management/commands/score_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__validate_contacts|apps/leadgen/management/commands/validate_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__migrations__0001_initial|apps/leadgen/migrations/0001_initial.py]] — evidence: `static_import`
- [[apps__leadgen__outreach|apps/leadgen/outreach.py]] — evidence: `static_import`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `static_import`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__scoring|apps/leadgen/scoring.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__validation|apps/leadgen/validation.py]] — evidence: `static_import`
- [[tests__leadgen_factories|tests/leadgen_factories.py]] — evidence: `static_import`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `static_import`
- [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]] — evidence: `static_import`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `static_import`
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `static_import`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `static_import`
- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `static_import`
- [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]] — evidence: `static_import`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `static_import`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `static_import`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `static_import`
- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `test_reference`
- [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]] — evidence: `test_reference`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `test_reference`
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `test_reference`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `test_reference`
- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `test_reference`
- [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]] — evidence: `test_reference`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `test_reference`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `test_reference`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `test_reference`
- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

