---
kind: source-module
source_path: apps/company_intel/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 3cc622a4a6c70f5df109b7311bc9358140a0e8690fee6b7ff1981227c4705fc5
---

# apps/company_intel/admin.py

Generated structural note. Source file is authoritative: `apps/company_intel/admin.py` (sha256 `3cc622a4a6c70f5d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/admin.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4911 bytes |
| Source sha256 | `3cc622a4a6c70f5df109b7311bc9358140a0e8690fee6b7ff1981227c4705fc5` |

## Entry points

- `CompanySourceAdmin` (public_class, line 20) — via `admin.register(CompanySource)`
- `CompanySourceRecordAdmin` (public_class, line 37) — via `admin.register(CompanySourceRecord)`
- `CompanySignalAdmin` (public_class, line 54) — via `admin.register(CompanySignal)`
- `CompanyEnrichmentAdmin` (public_class, line 62) — via `admin.register(CompanyEnrichment)`
- `CompanyJobOpportunityAdmin` (public_class, line 79) — via `admin.register(CompanyJobOpportunity)`
- `JobSourceReferenceAdmin` (public_class, line 94) — via `admin.register(JobSourceReference)`
- `CompanyQualificationAdmin` (public_class, line 102) — via `admin.register(CompanyQualification)`
- `CompanyEmploymentAdmin` (public_class, line 111) — via `admin.register(CompanyEmployment)`
- `CompanyScoreHistoryAdmin` (public_class, line 128) — via `admin.register(CompanyScoreHistory)`
- `CompanyTargetingRunAdmin` (public_class, line 136) — via `admin.register(CompanyTargetingRun)`
- `CompanyTargetingEventAdmin` (public_class, line 145) — via `admin.register(CompanyTargetingEvent)`
- `OutreachCompanyAssociationAdmin` (public_class, line 153) — via `admin.register(OutreachCompanyAssociation)`

## Classes

- `CompanySourceAdmin` (line 20) — inherits admin.ModelAdmin
- `CompanySourceRecordAdmin` (line 37) — inherits admin.ModelAdmin
- `CompanySignalAdmin` (line 54) — inherits admin.ModelAdmin
- `CompanyEnrichmentAdmin` (line 62) — inherits admin.ModelAdmin
- `CompanyJobOpportunityAdmin` (line 79) — inherits admin.ModelAdmin
- `JobSourceReferenceAdmin` (line 94) — inherits admin.ModelAdmin
- `CompanyQualificationAdmin` (line 102) — inherits admin.ModelAdmin
- `CompanyEmploymentAdmin` (line 111) — inherits admin.ModelAdmin
- `CompanyScoreHistoryAdmin` (line 128) — inherits admin.ModelAdmin
- `CompanyTargetingRunAdmin` (line 136) — inherits admin.ModelAdmin
- `CompanyTargetingEventAdmin` (line 145) — inherits admin.ModelAdmin
- `OutreachCompanyAssociationAdmin` (line 153) — inherits admin.ModelAdmin

## Functions

- None.

## Imports (first-party)

- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

