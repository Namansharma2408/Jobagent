---
kind: source-module
source_path: scripts/generate_career_pages.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 01558ac176542d8cab098d528083410dad688985e4f702c25b2c64837626fac2
---

# scripts/generate_career_pages.py

> Script to generate comprehensive career pages list for jobagent. This generates thousands of company career page URLs organized by: - Platform (Greenhouse, Lever, Ashby, Workday, Workable, Custom) - Region (USA, UK, France, Germany, Europe, Australia, Canada, South America, Saudi Arabia) - Remote-first companies - Regional job portals

Generated structural note. Source file is authoritative: `scripts/generate_career_pages.py` (sha256 `01558ac176542d8c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/generate_career_pages.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 114153 bytes |
| Source sha256 | `01558ac176542d8cab098d528083410dad688985e4f702c25b2c64837626fac2` |

## Entry points

- `generate_career_pages` (public_function, line 2188)
- `main` (public_function, line 2239)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `generate_career_pages()` (line 2188) — Generate the complete career pages list.
- `main()` (line 2239)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/career_pages.txt`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

