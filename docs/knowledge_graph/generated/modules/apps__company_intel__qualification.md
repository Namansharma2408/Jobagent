---
kind: source-module
source_path: apps/company_intel/qualification.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: d29a2cf2e05d01153474379a74c37df5265eaab8677cd7cb9bf430cf3a51b592
---

# apps/company_intel/qualification.py

> Company qualification: configurable scoring + hard rejection gates. Weights and thresholds live in ``config/automation.yaml → companyIntel``. Hard gates reject *before* the weighted score — a high score never rescues a gated company. Company qualification is independent of job matching: a top company does not imply every role there is suitable.

Generated structural note. Source file is authoritative: `apps/company_intel/qualification.py` (sha256 `d29a2cf2e05d0115…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/qualification.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12367 bytes |
| Source sha256 | `d29a2cf2e05d01153474379a74c37df5265eaab8677cd7cb9bf430cf3a51b592` |

## Entry points

- `location_eligible` (public_function, line 80)
- `company_intel_config` (public_function, line 107)
- `QualificationResult` (public_class, line 191) — via `dataclass`
- `qualify_company` (public_function, line 295)

## Classes

- `QualificationResult` (line 191)

## Functions

- `_contains_location_phrase(location: str, phrase: str)` (line 73) — Match a phrase at token boundaries, not as an arbitrary substring.
- `location_eligible(opportunities, eligible: list[str])` (line 80)
- `company_intel_config()` (line 107)
- `_weights()` (line 112)
- `_keywords()` (line 123)
- `_matches_role_keyword(title: str | None, keywords: list[str])` (line 131) — Match configured role keywords as whole words or complete phrases.
- `_eligible_countries()` (line 149)
- `_thresholds()` (line 157)
- `_batch_age_years(batch: str | None)` (line 176) — Years since the batch's start (Winter Jan, Summer Jun of batch year).
- `_hiring_activity(opportunities, waas_is_hiring: bool | None)` (line 199)
- `_role_relevance(opportunities)` (line 213)
- `_credibility(company: Company, record)` (line 237)
- `_compensation(opportunities)` (line 269)
- `_location_score(opportunities, eligible: list[str])` (line 276)
- `_activity_score(opportunities, record)` (line 287)
- `qualify_company(company: Company, *, trigger: str='manual', dry_run: bool=False)` (line 295) — Score one company. Marker-aware: a loop-marked calling thread is re-dispatched to a dedicated worker thread so the ORM never runs in the event-loop thread.
- `_qualify_company(company: Company, *, trigger: str, dry_run: bool)` (line 306)

## Imports (first-party)

- [[apps__company_intel__async_boundary|apps/company_intel/async_boundary.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_qualify|apps/company_intel/management/commands/company_intel_qualify.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `static_import`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `test_reference`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

