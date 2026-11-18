---
kind: source-module
source_path: apps/company_intel/orchestration.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 8b116694b556f9d1f6f10c8fe195be386ca41e62833071ea7cf9b219ac0e4a5f
---

# apps/company_intel/orchestration.py

> Company targeting orchestrator. Receives discovered companies and walks them through enrichment → qualification → people → opportunities → matching → outreach proposals, persisting every step. Failures are contained: one company or one step never blocks the rest, and a re-run resumes from the persisted state. The orchestrator **never applies to jobs and never sends outreach**. It prepares Discove…

Generated structural note. Source file is authoritative: `apps/company_intel/orchestration.py` (sha256 `8b116694b556f9d1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/orchestration.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14162 bytes |
| Source sha256 | `8b116694b556f9d1f6f10c8fe195be386ca41e62833071ea7cf9b219ac0e4a5f` |

## Entry points

- `start_or_resume` (public_function, line 60)
- `advance` (public_function, line 296)
- `run_summary` (public_function, line 360)

## Classes

- None.

## Functions

- `start_or_resume(company: Company)` (line 60)
- `_event(run: CompanyTargetingRun, from_state: str, to_state: str, step: str, detail: dict[str, Any], *, level: str='info')` (line 74)
- `_transition(run: CompanyTargetingRun, *, to_state: str, step: str, detail: dict[str, Any] | None=None, status: str | None=None, level: str='info')` (line 93)
- `_blocked(run: CompanyTargetingRun, *, step: str, error: str, to_state: str | None=None)` (line 113)
- `_step_enrich(run: CompanyTargetingRun, *, dry_run: bool)` (line 131)
- `_step_qualify(run: CompanyTargetingRun, *, dry_run: bool)` (line 155)
- `_step_people(run: CompanyTargetingRun, *, dry_run: bool)` (line 172)
- `_step_opportunities(run: CompanyTargetingRun, *, dry_run: bool)` (line 188)
- `_step_matching(run: CompanyTargetingRun, *, dry_run: bool)` (line 205)
- `_step_outreach(run: CompanyTargetingRun, *, dry_run: bool)` (line 250) — Propose (never send) outreach associations for top contacts.
- `advance(company: Company, *, dry_run: bool=False)` (line 296) — Advance a company through every remaining step. Idempotent. In ``dry_run`` mode the whole pass executes inside one transaction that is rolled back at the end — nothing is persisted (no run row, no ev…
- `_advance_entry(company: Company, *, dry_run: bool)` (line 310)
- `_advance(company: Company, *, dry_run: bool=False)` (line 319)
- `run_summary(run: CompanyTargetingRun)` (line 360)

## Imports (first-party)

- [[apps__company_intel__async_boundary|apps/company_intel/async_boundary.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `static_import`
- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `static_import`
- [[apps__discovery__scoring|apps/discovery/scoring.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_targeting|apps/company_intel/management/commands/company_intel_targeting.py]] — evidence: `static_import`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

