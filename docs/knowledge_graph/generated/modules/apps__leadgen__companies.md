---
kind: source-module
source_path: apps/leadgen/companies.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 3435b21989f064f04db43670afd0e5b9c23b01b3dd2fcb023eec76a7977f2492
---

# apps/leadgen/companies.py

> Company eligibility: size bands, industry fit and identity resolution. Three independent questions are answered here, and they are deliberately kept apart: 1. **Size eligibility** - is the employer inside the configured employee range? The answer is ``eligible``, ``ineligible`` or ``unknown``. ``unknown`` never silently becomes ``eligible``: the company goes to the review queue. 2. **Industry fit…

Generated structural note. Source file is authoritative: `apps/leadgen/companies.py` (sha256 `3435b21989f064f0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/companies.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17347 bytes |
| Source sha256 | `3435b21989f064f04db43670afd0e5b9c23b01b3dd2fcb023eec76a7977f2492` |

## Entry points

- `normalize_company_name` (public_function, line 54)
- `domain_of` (public_function, line 92)
- `company_key` (public_function, line 106)
- `size_band_for` (public_function, line 118)
- `size_eligibility` (public_function, line 128)
- `SizeAssessment` (public_class, line 161) — via `dataclass`
- `assess_size` (public_function, line 173)
- `classify_industry` (public_function, line 302)
- `is_target_industry` (public_function, line 316)
- `looks_like_brand` (public_function, line 336)
- `merge_employee_counts` (public_function, line 351)
- `load_company_sites` (public_function, line 405)
- `company_sites_from_database` (public_function, line 462)

## Classes

- `SizeAssessment` (line 161)
  - methods: `is_eligible`

## Functions

- `normalize_company_name(name: str | None)` (line 54) — Fold a company name for comparison (case/punctuation/legal suffix).
- `domain_of(website: str | None)` (line 92) — Extract a bare domain from a website URL.
- `company_key(name: str | None, website: str | None=None)` (line 106) — Stable dedup key for a company. The domain wins when it is known (a domain is a stronger identity signal than a name), otherwise the normalized name is used.
- `size_band_for(count: int | None)` (line 118) — Return the band label for an exact employee count.
- `size_eligibility(*, exact: int | None=None, minimum: int | None=None, maximum: int | None=None, min_employees: int=DEFAULT_MIN_EMPLOYEES, max_employees: int=DEFAULT_MAX_EMPLOYEES)` (line 128) — Decide whether a company is inside the configured size range. ``exact`` wins. A reported *range* is eligible when it overlaps the target range and ineligible only when it is entirely outside it. No u…
- `assess_size(*, exact: int | None=None, minimum: int | None=None, maximum: int | None=None, reported_exact: int | None=None, reported_min: int | None=None, reported_max: int | None=None, min_employees: int=DEFAULT_MIN_EMPLOYEES, max_employees: int=DEFAULT_MAX_EMPLOYEES)` (line 173) — Assess a company size, flagging conflicting evidence. ``reported_*`` carries a second, independent observation. When the two observations contradict each other the confidence becomes ``conflicting``…
- `classify_industry(raw: str | None)` (line 302) — Map a free-form industry string to a canonical industry.
- `is_target_industry(industry: str | None)` (line 316) — True when the industry plausibly employs software engineers.
- `looks_like_brand(name: str | None, parent_name: str | None=None)` (line 336) — Heuristic: does ``name`` look like a brand of ``parent_name``?
- `merge_employee_counts(*, current_exact: int | None, current_min: int | None, current_max: int | None, incoming_exact: int | None=None, incoming_min: int | None=None, incoming_max: int | None=None)` (line 351) — Merge two employee-count observations. Returns ``(exact, minimum, maximum, conflicting)``. An exact count always wins over a range. Two different exact counts are a conflict: the newer, higher-confid…
- `load_company_sites(path: str)` (line 405) — Read the list of companies whose public pages are harvested. The file is a CSV (``name,website`` and optionally ``country``, ``region``) or a JSON list of the same objects. A row without a website is…
- `company_sites_from_database(*, limit: int | None=None, countries: list[str] | None=None, require_size: bool=False, source_names: list[str] | None=None, min_employees: int | None=None, max_employees: int | None=None)` (line 462) — The employers of the database whose own team pages can be read. The list is built from the employers that were *already* resolved from a permitted public source: they have a website (there is nothing…

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__dedup|apps/leadgen/dedup.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__scoring|apps/leadgen/scoring.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__validation|apps/leadgen/validation.py]] — evidence: `static_import`
- [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

