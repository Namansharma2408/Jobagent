---
kind: source-module
source_path: apps/outreach/linkedin_hr.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 3ede67929ee3972b3a72b31d88ba818d380ec9f3de29becbc33007c200052303
---

# apps/outreach/linkedin_hr.py

Generated structural note. Source file is authoritative: `apps/outreach/linkedin_hr.py` (sha256 `3ede67929ee3972b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/linkedin_hr.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20425 bytes |
| Source sha256 | `3ede67929ee3972b3a72b31d88ba818d380ec9f3de29becbc33007c200052303` |

## Entry points

- `OutreachLogger` (public_class, line 53)
- `LinkedInHROutreacher` (public_class, line 126)

## Classes

- `OutreachLogger` (line 53)
  - methods: `__init__`, `_load`, `_flush`, `already_contacted`, `record`, `stats`
- `LinkedInHROutreacher` (line 126)
  - methods: `__init__`, `_sleep`, `_check_challenge`, `_render_note`, `_is_hr_headline`, `search_hr`, `_find_connect_button`, `_send_invite_with_note`, `_send_direct_message`, `send_connection_with_note`, `run`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__outreach__init|apps/outreach/__init__.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_outreach|tests/test_outreach.py]] — evidence: `static_import`

## Related tests

- [[tests__test_outreach|tests/test_outreach.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/outreach_log.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

