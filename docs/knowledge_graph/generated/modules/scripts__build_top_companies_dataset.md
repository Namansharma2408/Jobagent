---
kind: source-module
source_path: scripts/build_top_companies_dataset.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 1e7faee304fb50ba579ba1699b4f0c375631a53e60da5d90bbc1072e22fb1a8b
---

# scripts/build_top_companies_dataset.py

Generated structural note. Source file is authoritative: `scripts/build_top_companies_dataset.py` (sha256 `1e7faee304fb50ba…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/build_top_companies_dataset.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 15564 bytes |
| Source sha256 | `1e7faee304fb50ba579ba1699b4f0c375631a53e60da5d90bbc1072e22fb1a8b` |

## Entry points

- `check_greenhouse` (public_function, line 50)
- `check_lever` (public_function, line 76)
- `check_ashby` (public_function, line 100)
- `check_workable` (public_function, line 127)
- `VerifiedBoard` (public_class, line 177) — via `dataclass`
- `CompanyResult` (public_class, line 186) — via `dataclass`
- `verify_board` (public_function, line 211)
- `check_careers_url` (public_function, line 295)
- `process_company` (public_function, line 315)
- `write_json` (public_function, line 404)
- `to_raw_record` (public_function, line 425)
- `to_clean_record` (public_function, line 459)
- `write_career_pages_txt` (public_function, line 496)
- `main` (public_function, line 573)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `VerifiedBoard` (line 177)
- `CompanyResult` (line 186)

## Functions

- `check_greenhouse(token: str)` (line 50)
- `check_lever(token: str)` (line 76)
- `check_ashby(token: str)` (line 100)
- `check_workable(token: str)` (line 127)
- `verify_board(provider: str, token: str)` (line 211)
- `check_careers_url(url: str)` (line 295)
- `process_company(raw: dict)` (line 315)
- `write_json(path: Path, data)` (line 404)
- `to_raw_record(result: CompanyResult)` (line 425)
- `to_clean_record(result: CompanyResult)` (line 459)
- `write_career_pages_txt(results: list[CompanyResult])` (line 496)
- `main()` (line 573)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/career_pages.txt`
- `config/top_companies_seed.json`
- `data/career_sources/raw/top_companies.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

