---
kind: source-module
source_path: apps/company_intel/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: fc4c20b424f2a05d369014cc44109a94a95f05fea52539d3cfb5f22b13898b51
---

# apps/company_intel/models.py

> Company intelligence models (Phase 1 subset). Design notes: * The canonical company entity stays ``apps.leadgen.Company`` — no parallel company table. Ecosystem identity (Waas id/slug/batch) lives in :class:`CompanySourceRecord` as provenance. * :class:`CompanySource` is the company-source registry, the analog of ``apps.discovery.models.JobSource`` for company ecosystems.

Generated structural note. Source file is authoritative: `apps/company_intel/models.py` (sha256 `fc4c20b424f2a05d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/models.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20521 bytes |
| Source sha256 | `fc4c20b424f2a05d369014cc44109a94a95f05fea52539d3cfb5f22b13898b51` |

## Entry points

- `CompanySource` (public_class, line 17)
- `CompanySourceRecord` (public_class, line 74)
- `CompanySignal` (public_class, line 120)
- `CompanyEnrichment` (public_class, line 153)
- `CompanyJobOpportunity` (public_class, line 196)
- `CompanyQualification` (public_class, line 243)
- `CompanyScoreHistory` (public_class, line 275)
- `CompanyEmployment` (public_class, line 295)
- `CompanyTargetingRun` (public_class, line 340)
- `CompanyTargetingEvent` (public_class, line 404)
- `OutreachCompanyAssociation` (public_class, line 428)
- `JobSourceReference` (public_class, line 489)

## Classes

- `CompanySource` (line 17) — inherits models.Model — Registry row for one company ecosystem source (e.g. Waas directory).
  - methods: `__str__`
- `CompanySourceRecord` (line 74) — inherits models.Model — Provenance: one sighting of a company on one source. ``source_record_id`` is the source-native stable id. For Waas this is the slug (stable, unique, present on directory cards and detail pages); the…
  - methods: `__str__`
- `CompanySignal` (line 120) — inherits models.Model — Time-bound hiring/quality signal observed on a source. ``kind`` vocabulary: ``waas_is_hiring`` · ``visible_jobs`` · ``careers_page_seen`` · ``ats_detected`` · ``job_posted`` · ``job_closed``.
  - methods: `__str__`
- `CompanyEnrichment` (line 153) — inherits models.Model — Outcome of crawling a company's public web presence.
  - methods: `__str__`
- `CompanyJobOpportunity` (line 196) — inherits models.Model — Canonical opportunity: the same job seen on many sources is one row. Identity: ``fingerprint = sha256(company_id | normalized_title | normalized_location)``.
  - methods: `__str__`
- `CompanyQualification` (line 243) — inherits models.Model — Current qualification verdict for one company (one row per company).
  - methods: `__str__`
- `CompanyScoreHistory` (line 275) — inherits models.Model — Append-only score log — every scoring run adds one row.
  - methods: `__str__`
- `CompanyEmployment` (line 295) — inherits models.Model — Time-bound person ↔ company association discovered on a source. A person may change jobs: each observation updates ``observed_at`` / ``confidence``; associations to other companies are closed out whe…
  - methods: `__str__`
- `CompanyTargetingRun` (line 340) — inherits models.Model — One recoverable orchestration workflow per company. State is persisted on this row (``state``/``status``/``checkpoint``); every transition is also appended to ``CompanyTargetingEvent`` so the run is…
  - methods: `__str__`
- `CompanyTargetingEvent` (line 404) — inherits models.Model — Append-only audit log for targeting runs.
  - methods: `__str__`
- `OutreachCompanyAssociation` (line 428) — inherits models.Model — Proposed outreach between one contact and one company/opportunity. Draft-only: ``proposed`` associations are suggestions for the operator's existing outreach workflow. Never sent automatically from t…
  - methods: `__str__`
- `JobSourceReference` (line 489) — inherits models.Model — Provenance: which source(s) reported this opportunity.
  - methods: `__str__`

## Functions

- None.

## Data model

- `CompanySource` — django model, table `company_sources`
- `CompanySourceRecord` — django model, table `company_source_records`
- `CompanySignal` — django model, table `company_signals`
- `CompanyEnrichment` — django model, table `company_enrichments`
- `CompanyJobOpportunity` — django model, table `company_job_opportunities`
- `CompanyQualification` — django model, table `company_qualifications`
- `CompanyScoreHistory` — django model, table `company_score_history`
- `CompanyEmployment` — django model, table `company_employments`
- `CompanyTargetingRun` — django model, table `company_targeting_runs`
- `CompanyTargetingEvent` — django model, table `company_targeting_events`
- `OutreachCompanyAssociation` — django model, table `outreach_company_associations`
- `JobSourceReference` — django model, table `job_source_references`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__admin|apps/company_intel/admin.py]] — evidence: `static_import`
- [[apps__company_intel__admin_api|apps/company_intel/admin_api.py]] — evidence: `static_import`
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`
- [[apps__company_intel__management__commands__company_intel_targeting|apps/company_intel/management/commands/company_intel_targeting.py]] — evidence: `static_import`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `static_import`
- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `static_import`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `static_import`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `static_import`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `static_import`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `static_import`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `test_reference`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `test_reference`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `test_reference`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `test_reference`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `test_reference`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `test_reference`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

