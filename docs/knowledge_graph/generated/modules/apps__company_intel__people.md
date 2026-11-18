---
kind: source-module
source_path: apps/company_intel/people.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 738258241fef180f38e183df5e8071bcfacb92a747c6d5551a8b76ad8aec336f
---

# apps/company_intel/people.py

> Company-aware people intelligence. Two entry points, both offline-safe: * :func:`associate_founders` — Waas-embedded founder LinkedIn URLs → leadgen.Contact + CompanyEmployment (source ``waas``). * :func:`promote_candidates` — ranked candidates already produced by the existing LinkedIn people workflow (``apps.outreach``) → leadgen.Contact + CompanyEmployment (source ``linkedin``). This module nev…

Generated structural note. Source file is authoritative: `apps/company_intel/people.py` (sha256 `738258241fef180f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/people.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11786 bytes |
| Source sha256 | `738258241fef180f38e183df5e8071bcfacb92a747c6d5551a8b76ad8aec336f` |

## Entry points

- `PeopleStats` (public_class, line 74) — via `dataclass`
- `associate_founders` (public_function, line 193)
- `promote_candidates` (public_function, line 257)
- `candidates_from_people_store` (public_function, line 336)

## Classes

- `PeopleStats` (line 74)
  - methods: `to_dict`

## Functions

- `_slug_of(linkedin_url: str)` (line 54)
- `_confidence_level(score: float)` (line 65)
- `_find_or_create_contact(*, full_name: str, linkedin_url: str | None, job_title: str | None, company_name: str, source_name: str, source_record_id: str, source_url: str | None, persona_category: str, role_category: str, confidence: float, dry_run: bool)` (line 87)
- `_record_employment(contact: Contact, company: LeadgenCompany, *, role_category: str, job_title: str | None, source: str, source_detail: str | None, confidence: float, dry_run: bool, stats: PeopleStats)` (line 153)
- `associate_founders(company: LeadgenCompany, *, dry_run: bool=False)` (line 193) — Create/find contacts + employments for Waas-listed founders. Marker-aware: a loop-marked calling thread is re-dispatched to a dedicated worker thread.
- `_associate_founders(company: LeadgenCompany, *, dry_run: bool=False)` (line 205)
- `promote_candidates(company: LeadgenCompany, candidates: Iterable[dict[str, Any]], *, dry_run: bool=False)` (line 257) — Promote existing people-workflow candidates into contacts/employments. ``candidates`` are dicts shaped like ``PeopleCandidateStore`` rows: ``profile_url``, ``name``, ``title``, ``category``, ``score`…
- `_promote_candidates(company: LeadgenCompany, candidates: Iterable[dict[str, Any]], *, dry_run: bool)` (line 276)
- `candidates_from_people_store(store, company_name: str, *, limit: int=200)` (line 336) — Read classified/queued candidates for one company, without browsing. Uses only the public store API (``fetch_queue_batch``) and filters by company name — no LinkedIn access implied or performed.

## Imports (first-party)

- [[apps__company_intel__async_boundary|apps/company_intel/async_boundary.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_people|apps/company_intel/management/commands/company_intel_people.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `name_heuristic`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

