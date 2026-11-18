---
kind: source-module
source_path: apps/outreach/people_selectors.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 0304490d02c3169d517898643ba48829d03f6eb87c20628ed30c8d70f6bddad8
---

# apps/outreach/people_selectors.py

> Centralized LinkedIn People/profile DOM selectors. Selectors intentionally avoid generated LinkedIn ``dj...`` classes. The People page contains many employee/recommendation cards, so callers must scope connection actions to the intended candidate rather than using the first generic Connect control on the page.

Generated structural note. Source file is authoritative: `apps/outreach/people_selectors.py` (sha256 `0304490d02c3169d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/people_selectors.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3226 bytes |
| Source sha256 | `0304490d02c3169d517898643ba48829d03f6eb87c20628ed30c8d70f6bddad8` |

## Entry points

- `company_people_link_selector` (public_function, line 33)

## Classes

- None.

## Functions

- `company_people_link_selector(company_slug: str)` (line 33) — Return the company-specific People tab anchor selector.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `static_import`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `static_import`

## Related tests

- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `test_reference`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

