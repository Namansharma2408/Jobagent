---
kind: source-module
source_path: apps/leadgen/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 8964b30c968ead87898d732d253aa3e0a2490dc3d1f16c342890ae7550f65beb
---

# apps/leadgen/models.py

> Relational schema for the hiring-manager discovery system. Three record families: ``Company`` One row per employer. Carries the size evidence (exact count or reported band), the industry, the parent/subsidiary relation and the verification state of the company itself. ``Contact`` One row per discovered person. Carries the persona classification, the hiring evidence, the lead score, the outreach w…

Generated structural note. Source file is authoritative: `apps/leadgen/models.py` (sha256 `8964b30c968ead87…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/models.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 22633 bytes |
| Source sha256 | `8964b30c968ead87898d732d253aa3e0a2490dc3d1f16c342890ae7550f65beb` |

## Entry points

- `Company` (public_class, line 110)
- `ContactQuerySet` (public_class, line 166)
- `Contact` (public_class, line 227)
- `ContactSourceRecord` (public_class, line 379)
- `SearchQueryRecord` (public_class, line 413)
- `DiscoveryLedgerEntry` (public_class, line 461)
- `ReviewItem` (public_class, line 507)

## Classes

- `Company` (line 110) — inherits models.Model — An employer that a contact is associated with.
  - methods: `__str__`
- `ContactQuerySet` (line 166) — inherits models.QuerySet — Query helpers for the contact table. ``eligible()`` is the SQL translation of :attr:`Contact.is_eligible`. Both must agree: the property is used for single rows, the queryset for bulk work (exports,…
  - methods: `eligible`
- `Contact` (line 227) — inherits models.Model — A discovered hiring decision-maker or technical recruiter.
  - methods: `__str__`, `is_eligible`
- `ContactSourceRecord` (line 379) — inherits models.Model — Provenance for one sighting of a contact by one source.
  - methods: `__str__`
- `SearchQueryRecord` (line 413) — inherits models.Model — Registry entry for one planned search query.
  - methods: `__str__`
- `DiscoveryLedgerEntry` (line 461) — inherits models.Model — One execution of a query: counts, errors, checkpoint.
  - methods: `__str__`
- `ReviewItem` (line 507) — inherits models.Model — A record that needs a human decision before it is usable.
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

- [[apps__company_intel__admin_api|apps/company_intel/admin_api.py]] — evidence: `static_import`
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__management__commands__company_intel_people|apps/company_intel/management/commands/company_intel_people.py]] — evidence: `static_import`
- [[apps__company_intel__management__commands__company_intel_qualify|apps/company_intel/management/commands/company_intel_qualify.py]] — evidence: `static_import`
- [[apps__company_intel__management__commands__company_intel_targeting|apps/company_intel/management/commands/company_intel_targeting.py]] — evidence: `static_import`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `static_import`
- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `static_import`
- [[apps__email_discovery__api__views|apps/email_discovery/api/views.py]] — evidence: `static_import`
- [[apps__email_discovery__core__domain_memory|apps/email_discovery/core/domain_memory.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__company_resolver|apps/email_discovery/discovery/company_resolver.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__database|apps/email_discovery/discovery/database.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__pattern_inference|apps/email_discovery/discovery/pattern_inference.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__public_web|apps/email_discovery/discovery/public_web.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_discover|apps/email_discovery/management/commands/email_discover.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_stats|apps/email_discovery/management/commands/email_stats.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__batch|apps/email_discovery/processing/batch.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__deduplication|apps/email_discovery/processing/deduplication.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_verification|apps/email_discovery/tests/test_verification.py]] — evidence: `static_import`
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
- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__leadgen_factories|tests/leadgen_factories.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `static_import`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `static_import`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `static_import`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `static_import`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `static_import`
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

- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `test_reference`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `test_reference`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `test_reference`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `test_reference`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `test_reference`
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

