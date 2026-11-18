---
kind: source-module
source_path: scripts/filter_greenhouse_jobs.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 2932a8ed8d362289dd32814eaf00a84cf169be26618292625c1c714f9d71e50f
---

# scripts/filter_greenhouse_jobs.py

Generated structural note. Source file is authoritative: `scripts/filter_greenhouse_jobs.py` (sha256 `2932a8ed8d362289…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/filter_greenhouse_jobs.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 30966 bytes |
| Source sha256 | `2932a8ed8d362289dd32814eaf00a84cf169be26618292625c1c714f9d71e50f` |

## Entry points

- `normalize_text` (public_function, line 286)
- `title_of` (public_function, line 317)
- `company_of` (public_function, line 337)
- `matches_any` (public_function, line 368)
- `local_classify` (public_function, line 383)
- `mistral_classify` (public_function, line 545)
- `init_cache` (public_function, line 676)
- `cache_key` (public_function, line 710)
- `get_cached` (public_function, line 726)
- `put_cached` (public_function, line 757)
- `iter_records` (public_function, line 798)
- `append_jsonl` (public_function, line 898)
- `save_report` (public_function, line 927)
- `main` (public_function, line 954)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `normalize_text(value: Any)` (line 286)
- `title_of(record: dict[str, Any])` (line 317)
- `company_of(record: dict[str, Any])` (line 337)
- `matches_any(text: str, patterns: list[re.Pattern])` (line 368)
- `local_classify(title: str)` (line 383)
- `mistral_classify(session: requests.Session, api_key: str, title: str, company: str)` (line 545)
- `init_cache(path: Path)` (line 676)
- `cache_key(title: str, company: str)` (line 710)
- `get_cached(connection: sqlite3.Connection, key: str)` (line 726)
- `put_cached(connection: sqlite3.Connection, key: str, title: str, company: str, result: dict[str, Any])` (line 757)
- `iter_records(path: Path)` (line 798) — Supports: 1. JSON array 2. JSONL / NDJSON For a huge JSON array, ijson is used so we don't load the entire dataset into RAM.
- `append_jsonl(path: Path, record: dict[str, Any])` (line 898)
- `save_report(path: Path, stats: dict[str, Any])` (line 927)
- `main()` (line 954)

## Data model

- SQL table `decisions` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `MISTRAL_API_KEY`

Config/data paths:
- `data/career_sources/filtered/filter_report.json`
- `data/career_sources/filtered/mistral_filter_cache.sqlite3`
- `data/career_sources/greenhouse_questions.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

