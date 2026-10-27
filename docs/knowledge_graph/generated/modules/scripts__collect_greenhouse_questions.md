---
kind: source-module
source_path: scripts/collect_greenhouse_questions.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: efbdd7b2348f962c4b98006680fc313592fa5307ad5c70f14c1207b93e2f654a
---

# scripts/collect_greenhouse_questions.py

Generated structural note. Source file is authoritative: `scripts/collect_greenhouse_questions.py` (sha256 `efbdd7b2348f962c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/collect_greenhouse_questions.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 17155 bytes |
| Source sha256 | `efbdd7b2348f962c4b98006680fc313592fa5307ad5c70f14c1207b93e2f654a` |

## Entry points

- `now_iso` (public_function, line 38)
- `normalize_url` (public_function, line 42)
- `extract_board_token` (public_function, line 46)
- `greenhouse_urls` (public_function, line 98)
- `find_board_token` (public_function, line 138)
- `get_json` (public_function, line 161)
- `get_board` (public_function, line 238)
- `get_jobs` (public_function, line 253)
- `get_job_questions` (public_function, line 279)
- `extract_questions` (public_function, line 304)
- `normalize_job` (public_function, line 384)
- `load_companies` (public_function, line 430)
- `load_existing` (public_function, line 473)
- `save_results` (public_function, line 514)
- `save_raw` (public_function, line 543)
- `main` (public_function, line 579)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `now_iso()` (line 38)
- `normalize_url(url: str)` (line 42)
- `extract_board_token(url: str)` (line 46) — Extract the Greenhouse board token from URLs such as: https://boards.greenhouse.io/bungie https://job-boards.greenhouse.io/bungie https://boards.greenhouse.io/bungie/jobs/123
- `greenhouse_urls(company: dict[str, Any])` (line 98) — Collect possible Greenhouse URLs from the normalized company record.
- `find_board_token(company: dict[str, Any])` (line 138)
- `get_json(session: requests.Session, url: str, *, timeout: int=20, retries: int=3)` (line 161)
- `get_board(session: requests.Session, token: str)` (line 238)
- `get_jobs(session: requests.Session, token: str)` (line 253)
- `get_job_questions(session: requests.Session, token: str, job_id: int | str)` (line 279)
- `extract_questions(job: dict[str, Any])` (line 304)
- `normalize_job(company: dict[str, Any], token: str, job: dict[str, Any], detailed_job: dict[str, Any])` (line 384)
- `load_companies(path: Path)` (line 430)
- `load_existing(path: Path)` (line 473)
- `save_results(path: Path, results: list[dict[str, Any]])` (line 514)
- `save_raw(raw_dir: Path, company: str, job_id: int | str, data: dict[str, Any])` (line 543)
- `main()` (line 579)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/career_sources/cleaned/companies.json`
- `data/career_sources/greenhouse_questions.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

