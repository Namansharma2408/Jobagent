---
kind: source-module
source_path: scripts/discover_linkedin_people.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: ce8505f03af6b5992bcbb03bf40b252e25a833e2a490f1ec88f43f7fa7bbac2c
---

# scripts/discover_linkedin_people.py

Generated structural note. Source file is authoritative: `scripts/discover_linkedin_people.py` (sha256 `ce8505f03af6b599…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/discover_linkedin_people.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 16741 bytes |
| Source sha256 | `ce8505f03af6b5992bcbb03bf40b252e25a833e2a490f1ec88f43f7fa7bbac2c` |

## Entry points

- `is_challenge_url` (public_function, line 54)
- `canonical_profile_url` (public_function, line 60)
- `save_diagnostics` (public_function, line 100)
- `read_text` (public_function, line 143)
- `find_result_links` (public_function, line 155)
- `find_result_container` (public_function, line 168)
- `extract_card` (public_function, line 196)
- `extract_name` (public_function, line 259)
- `extract_card` (public_function, line 278)
- `append_csv` (public_function, line 324)
- `discover_people` (public_function, line 390)
- `main` (public_function, line 565)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `is_challenge_url(url: str)` (line 54) — Detect common LinkedIn verification URLs.
- `canonical_profile_url(raw_url: str)` (line 60) — Normalize a LinkedIn profile URL and reject non-profile URLs.
- `save_diagnostics(page)` (line 100) — Save the current page for debugging selector problems.
- `read_text(locator, selector: str)` (line 143) — Read a nested element's text without failing the record.
- `find_result_links(page)` (line 155) — Return links pointing to LinkedIn profiles. Avoid using 'main li' because it selects generic navigation, pagination, and other unrelated list elements.
- `find_result_container(link)` (line 168) — Find a nearby ancestor containing the result's headline or location.
- `extract_card(link, query: str)` (line 196) — Extract a profile URL and available visible result information.
- `extract_name(container, link)` (line 259) — Try known result-title elements, then the profile link text.
- `extract_card(link, query: str)` (line 278) — Extract one profile from its link and nearest result container.
- `append_csv(output: Path, records: list[dict[str, str]])` (line 324) — Append new profile URLs while preserving existing CSV entries.
- `discover_people(query: str, limit: int, output: Path, keep_browser_open: bool=True)` (line 390) — Collect visible People Search results without contacting anyone.
- `main()` (line 565)

## Imports (first-party)

- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `name_heuristic`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

