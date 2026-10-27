---
kind: source-module
source_path: scripts/clean_career_dataset.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 81bd3e6a1d7257d93a24c1678d26092ba2e7b696a161f39e5a544d52df825168
---

# scripts/clean_career_dataset.py

Generated structural note. Source file is authoritative: `scripts/clean_career_dataset.py` (sha256 `81bd3e6a1d7257d9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/clean_career_dataset.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 22817 bytes |
| Source sha256 | `81bd3e6a1d7257d93a24c1678d26092ba2e7b696a161f39e5a544d52df825168` |

## Entry points

- `clean_string` (public_function, line 132)
- `normalize_company_name` (public_function, line 144)
- `normalize_token` (public_function, line 153)
- `normalize_country` (public_function, line 162)
- `normalize_tech` (public_function, line 176)
- `normalize_url` (public_function, line 190)
- `normalize_url_list` (public_function, line 291)
- `detect_ats` (public_function, line 317)
- `canonical_company_key` (public_function, line 340)
- `ATSLink` (public_class, line 356)
- `CareerCompany` (public_class, line 370)
- `normalize_list` (public_function, line 422)
- `normalize_company` (public_function, line 451)
- `deduplicate_companies` (public_function, line 657)
- `merge_strings` (public_function, line 742)
- `merge_urls` (public_function, line 763)
- `merge_ats` (public_function, line 785)
- `load_json` (public_function, line 813)
- `write_json` (public_function, line 850)
- `write_report` (public_function, line 875)
- `parse_args` (public_function, line 917)
- `main` (public_function, line 964)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `ATSLink` (line 356) — inherits BaseModel
  - methods: `clean_provider`
- `CareerCompany` (line 370) — inherits BaseModel
  - methods: `validate_name`

## Functions

- `clean_string(value: Any)` (line 132)
- `normalize_company_name(value: Any)` (line 144)
- `normalize_token(value: Any)` (line 153)
- `normalize_country(value: Any)` (line 162)
- `normalize_tech(value: Any)` (line 176)
- `normalize_url(value: Any)` (line 190) — Normalize a URL without performing network requests. Examples: www.example.com -> https://www.example.com https://example.com/ -> https://example.com/ Invalid strings return None.
- `normalize_url_list(values: Any)` (line 291)
- `detect_ats(url: str)` (line 317)
- `canonical_company_key(name: str)` (line 340)
- `normalize_list(values: Any, normalizer)` (line 422)
- `normalize_company(raw: dict[str, Any], stats: Counter)` (line 451)
- `deduplicate_companies(companies: list[CareerCompany], stats: Counter)` (line 657)
- `merge_strings(first: list[str], second: list[str])` (line 742)
- `merge_urls(first: list[HttpUrl], second: list[HttpUrl])` (line 763)
- `merge_ats(first: list[ATSLink], second: list[ATSLink])` (line 785)
- `load_json(path: Path)` (line 813)
- `write_json(path: Path, data: list[dict[str, Any]])` (line 850)
- `write_report(path: Path, stats: Counter, input_count: int, output_count: int)` (line 875)
- `parse_args()` (line 917)
- `main()` (line 964)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

