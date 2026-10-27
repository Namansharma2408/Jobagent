---
kind: source-module
source_path: tests/leadgen_factories.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: bee6137e4224117951d872e2a56eb08855a88b4f214816cba26e871535fc9c2f
---

# tests/leadgen_factories.py

> Shared factories for the leadgen test-suite (not a test module).

Generated structural note. Source file is authoritative: `tests/leadgen_factories.py` (sha256 `bee6137e42241179…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/leadgen_factories.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4703 bytes |
| Source sha256 | `bee6137e4224117951d872e2a56eb08855a88b4f214816cba26e871535fc9c2f` |

## Entry points

- `utcnow` (public_function, line 11)
- `make_record` (public_function, line 15)
- `make_company` (public_function, line 62)
- `make_contact` (public_function, line 84)
- `stale_timestamp` (public_function, line 140)

## Classes

- None.

## Functions

- `utcnow()` (line 11)
- `make_record(*, source_name: str='csv_import', source_record_id: str='r1', full_name: str='Ada Lovelace', title: str='Engineering Manager', company: str='Analytical Engines', website: str='https://analytical-engines.example', profile_url: str='https://www.linkedin.com/in/ada-lovelace', country: str='United Kingdom', region: str='Europe', city: str='London', industry: str='Software & SaaS', employee_count_exact: int | None=200, employee_count_min: int | None=None, employee_count_max: int | None=None, job_postings_url: str='', job_families: list[str] | None=None, location: str='', permission_basis: str='user_provided_export', observed_at: datetime | None=None, raw: dict | None=None)` (line 15)
- `make_company(*, name: str='Analytical Engines', domain: str | None='analytical-engines.example', exact: int | None=200, industry: str='Software & SaaS', verification_status: str='verified')` (line 62)
- `make_contact(*, full_name: str='Ada Lovelace', title: str='Engineering Manager', company: Company | None=None, persona: str='tier_a_direct_technical_hiring', country: str='United Kingdom', region: str='Europe', city: str='London', industry: str='Software & SaaS', profile_url: str | None=None, exact: int | None=200, verification_status: str='verified', lead_score: float=70.0, opt_out: bool=False, do_not_contact: bool=False, outreach_status: str='not_reviewed', source_name: str='csv_import', source_record_id: str='r1', notes: str | None=None)` (line 84)
- `stale_timestamp(days: int=900)` (line 140)

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_dedup|tests/test_leadgen_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_geo|tests/test_leadgen_geo.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

