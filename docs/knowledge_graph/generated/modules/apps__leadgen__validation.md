---
kind: source-module
source_path: apps/leadgen/validation.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 80506c69bceedfed7e72234576f8814c2e6971ad055fee9105e88a3104cd68ca
---

# apps/leadgen/validation.py

> Validation pipeline: profile, employment, company and hiring evidence. Validation never invents data. When a fact cannot be verified the record says so explicitly (``profile_url_status``, an empty evidence block, ``needs_review``) instead of carrying a plausible-looking default.

Generated structural note. Source file is authoritative: `apps/leadgen/validation.py` (sha256 `80506c69bceedfed…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/validation.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14550 bytes |
| Source sha256 | `80506c69bceedfed7e72234576f8814c2e6971ad055fee9105e88a3104cd68ca` |

## Entry points

- `ProfileValidation` (public_class, line 57) — via `dataclass`
- `normalize_profile_url` (public_function, line 68)
- `EmploymentValidation` (public_class, line 145) — via `dataclass`
- `validate_employment` (public_function, line 156)
- `HiringEvidence` (public_class, line 191) — via `dataclass`
- `assess_hiring_evidence` (public_function, line 210)
- `CompanyValidation` (public_class, line 258) — via `dataclass`
- `validate_company` (public_function, line 272)
- `ContactValidation` (public_class, line 318) — via `dataclass`
- `validate_contact` (public_function, line 343)
- `stale_cutoff` (public_function, line 433)
- `size_only_eligibility` (public_function, line 438)

## Classes

- `ProfileValidation` (line 57)
  - methods: `is_usable`
- `EmploymentValidation` (line 145)
  - methods: `confidence_penalty`
- `HiringEvidence` (line 191)
  - methods: `to_dict`
- `CompanyValidation` (line 258)
  - methods: `is_eligible`
- `ContactValidation` (line 318)
  - methods: `is_rejected`

## Functions

- `normalize_profile_url(url: str | None, *, allowed_hosts: tuple[str, ...]=DEFAULT_PROFILE_HOSTS)` (line 68) — Validate and canonicalize a professional profile URL. The canonical form of a LinkedIn profile is ``https://www.linkedin.com/in/<slug>``. A company page, a job page or a malformed URL is reported as…
- `validate_employment(*, observed_at: datetime | None, last_verified_at: datetime | None=None, title_looks_historical: bool=False, now: datetime | None=None, max_age_days: int=DEFAULT_MAX_EMPLOYMENT_AGE_DAYS)` (line 156) — Check whether the employment observation is still usable.
- `assess_hiring_evidence(*, job_postings_url: str | None, job_families: list[str] | None, persona: str, title: str | None=None)` (line 210) — Record what - if anything - shows that this person is hiring. A job-postings URL is public hiring evidence. A title alone is *not*: it shows responsibility, not an open requisition, and the evidence…
- `validate_company(*, employee_count_exact: int | None, employee_count_min: int | None, employee_count_max: int | None, industry: str | None, min_employees: int=50, max_employees: int=5000, reported_exact: int | None=None, reported_min: int | None=None, reported_max: int | None=None)` (line 272) — Validate the company behind a contact.
- `_confidence_level(score: float, thresholds: dict[str, float] | None=None)` (line 334)
- `validate_contact(*, full_name: str, current_job_title: str | None, profile_url: str | None, persona: str, employment: EmploymentValidation, hiring_evidence: HiringEvidence, company: CompanyValidation, profile_hosts: tuple[str, ...]=DEFAULT_PROFILE_HOSTS, confidence_thresholds: dict[str, float] | None=None)` (line 343) — Combine the individual checks into a verification verdict.
- `stale_cutoff(now: datetime | None=None, days: int=DEFAULT_MAX_EMPLOYMENT_AGE_DAYS)` (line 433)
- `size_only_eligibility(*, exact: int | None, minimum: int | None, maximum: int | None, min_employees: int=50, max_employees: int=5000)` (line 438) — Thin wrapper used by the model property.

## Imports (first-party)

- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

