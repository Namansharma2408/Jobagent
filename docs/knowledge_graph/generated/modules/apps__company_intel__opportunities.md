---
kind: source-module
source_path: apps/company_intel/opportunities.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 8c904ea58c04d5d4157b223f65c08481efb161bb96341fd4d49702fe4976ca0a
---

# apps/company_intel/opportunities.py

> Canonical job opportunities: dedupe Waas/ATS/other sightings into one row. Identity: ``sha256(company_id | normalized_title | normalized_location)``. Different sources with the same company + title + location are the same opportunity; each keeps its own :class:`JobSourceReference` provenance. Cross-provider external ids never merge opportunities by themselves. Waas jobs enter ``discovered_jobs``…

Generated structural note. Source file is authoritative: `apps/company_intel/opportunities.py` (sha256 `8c904ea58c04d5d4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/opportunities.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11044 bytes |
| Source sha256 | `8c904ea58c04d5d4157b223f65c08481efb161bb96341fd4d49702fe4976ca0a` |

## Entry points

- `normalize_title` (public_function, line 43)
- `normalize_location` (public_function, line 49)
- `opportunity_fingerprint` (public_function, line 55)
- `IngestStats` (public_class, line 68) — via `dataclass`
- `ingest_waas_jobs` (public_function, line 182)
- `sighting_careers_url` (public_function, line 311)
- `mark_stale_opportunities` (public_function, line 325)

## Classes

- `IngestStats` (line 68)
  - methods: `to_dict`

## Functions

- `normalize_title(title: str | None)` (line 43)
- `normalize_location(location: str | None)` (line 49)
- `opportunity_fingerprint(company_id: Any, title: str | None, location: str | None)` (line 55)
- `_resolved_location(sighting: JobSighting)` (line 81) — Return one canonical location value for both identity and storage.
- `_sighting_to_normalized(sighting: JobSighting, company: Company)` (line 88)
- `_upsert_opportunity(company: Company, sighting: JobSighting)` (line 126)
- `ingest_waas_jobs(jobs: list[JobSighting], *, company: Company, source: CompanySource | None=None, run_id: str='')` (line 182) — Persist Waas job sightings: DiscoveredJob + opportunity + provenance. Marker-aware: when the calling thread carries a running-loop marker (e.g. after Playwright sync calls) the whole unit runs in a d…
- `_ingest_waas_jobs(jobs: list[JobSighting], *, company: Company, source: CompanySource | None, run_id: str)` (line 206)
- `sighting_careers_url(company: Company)` (line 311) — Return the YC source profile URL used by the current ATS adapter. Note: this is the existing source-record URL behaviour. It should only be changed after confirming what the ATSCompany.careers_url co…
- `mark_stale_opportunities(*, company: Company, seen_fingerprints: set[str])` (line 325) — Expire active opportunities absent from a *complete* refresh. The caller is responsible for invoking this only after a complete, successful refresh. In particular, never pass an empty set merely beca…
- `_mark_stale_opportunities(*, company: Company, seen_fingerprints: set[str])` (line 344)

## Imports (first-party)

- [[apps__company_intel__async_boundary|apps/company_intel/async_boundary.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `static_import`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `test_reference`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `test_reference`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `test_reference`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

