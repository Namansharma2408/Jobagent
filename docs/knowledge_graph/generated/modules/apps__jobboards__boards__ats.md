---
kind: source-module
source_path: apps/jobboards/boards/ats.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: d637e7b6331800617d60cead44ff99424d748104041aca9c85ba9d1ffbc6c6a6
---

# apps/jobboards/boards/ats.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/ats.py` (sha256 `d637e7b633180061…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/ats.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10357 bytes |
| Source sha256 | `d637e7b6331800617d60cead44ff99424d748104041aca9c85ba9d1ffbc6c6a6` |

## Entry points

- `fetch_greenhouse_jobs` (public_function, line 44)
- `fetch_lever_jobs` (public_function, line 82)
- `fetch_ashby_jobs` (public_function, line 115)
- `fetch_workable_jobs` (public_function, line 148)
- `ATSFilter` (public_class, line 192) — via `dataclass`
- `title_matches_software_role` (public_function, line 224)
- `location_matches` (public_function, line 244)
- `load_verified_boards` (public_function, line 281)
- `stream_ats_jobs` (public_function, line 332)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `ATSFilter` (line 192)

## Functions

- `fetch_greenhouse_jobs(token: str)` (line 44)
- `fetch_lever_jobs(token: str)` (line 82)
- `fetch_ashby_jobs(token: str)` (line 115)
- `fetch_workable_jobs(token: str)` (line 148)
- `_contains_keyword(text: str, keywords: list[str])` (line 206)
- `title_matches_software_role(title: str, ats_filter: ATSFilter)` (line 224)
- `location_matches(location: str, ats_filter: ATSFilter)` (line 244)
- `load_verified_boards(dataset_path: Path, enabled_providers: list[str], min_board_jobs: int)` (line 281)
- `stream_ats_jobs(config_path: Path=DEFAULT_CONFIG, dataset_path: Path | None=None)` (line 332)

## Imports (first-party)

- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__boards__ats_board|apps/jobboards/boards/ats_board.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `config/ats_config.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

