---
kind: source-module
source_path: apps/discovery/ats/companies.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: dccf617a39a1e6053c1409cab84c2fb30adf11ec99dde8022eed04bf68520057
---

# apps/discovery/ats/companies.py

> Company sources for ATS discovery. Two sources, same :class:`ATSCompany` shape: 1. :class:`apps.discovery.models.ATSCompany` rows (admin-editable, durable ``last_discovered_at``) — preferred. 2. The verified-boards dataset (``data/career_sources/cleaned/*.json`` + ``config/ats_config.json``) — the same source the legacy ``apps.jobboards.boards.ats`` streamer reads, reused here so ATS companies do…

Generated structural note. Source file is authoritative: `apps/discovery/ats/companies.py` (sha256 `dccf617a39a1e605…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/companies.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3697 bytes |
| Source sha256 | `dccf617a39a1e6053c1409cab84c2fb30adf11ec99dde8022eed04bf68520057` |

## Entry points

- `load_enabled_companies` (public_function, line 28)
- `load_companies_from_dataset` (public_function, line 52)
- `describe_company` (public_function, line 102)

## Classes

- None.

## Functions

- `load_enabled_companies(*, limit: int | None=None, provider: str | None=None)` (line 28) — Load enabled companies from the DB model.
- `load_companies_from_dataset(dataset_path: Path | str=DEFAULT_DATASET, config_path: Path | str=DEFAULT_CONFIG)` (line 52) — Build company entries from the verified-boards dataset + ATS config. Mirrors ``apps.jobboards.boards.ats.load_verified_boards`` so both readers agree on which boards are enabled.
- `describe_company(company: ATSCompany)` (line 102)

## Imports (first-party)

- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__management__commands__ats_discover|apps/discovery/management/commands/ats_discover.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/ats_config.json`
- `data/career_sources/cleaned/top_companies.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

