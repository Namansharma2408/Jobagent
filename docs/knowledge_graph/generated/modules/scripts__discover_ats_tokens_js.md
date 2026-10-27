---
kind: source-module
source_path: scripts/discover_ats_tokens_js.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 172a6f93d4c6bb29db45986aeaaa45fb4c7246d2f6ef84ff521341d40ce657ee
---

# scripts/discover_ats_tokens_js.py

Generated structural note. Source file is authoritative: `scripts/discover_ats_tokens_js.py` (sha256 `172a6f93d4c6bb29…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/discover_ats_tokens_js.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 4516 bytes |
| Source sha256 | `172a6f93d4c6bb29db45986aeaaa45fb4c7246d2f6ef84ff521341d40ce657ee` |

## Entry points

- `main` (public_function, line 49)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `main()` (line 49)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/top_companies_seed.json`
- `data/career_sources/cleaned/top_companies.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

