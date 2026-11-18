---
kind: source-module
source_path: apps/authagent/auth.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: authagent
language: python
extraction: exact
sha256: df77ccb2b73ba5dc411887c8684c6d34eb28645e71652dc5950cd4f0ed24b951
---

# apps/authagent/auth.py

Generated structural note. Source file is authoritative: `apps/authagent/auth.py` (sha256 `df77ccb2b73ba5dc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/authagent/auth.py` |
| Subsystem | `authagent` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4506 bytes |
| Source sha256 | `df77ccb2b73ba5dc411887c8684c6d34eb28645e71652dc5950cd4f0ed24b951` |

## Entry points

- `LinkedInAuth` (public_class, line 20)

## Classes

- `LinkedInAuth` (line 20)
  - methods: `__init__`, `start`, `stop`, `_is_challenge`, `_is_logged_in`, `_manual_challenge`, `login`

## Functions

- None.

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__harvest|apps/applications/harvest.py]] — evidence: `static_import`
- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `static_import`
- [[dom_debug__0213623c|dom-debug.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__collect_form_data|scripts/collect_form_data.py]] — evidence: `static_import`
- [[scripts__discover_linkedin_people|scripts/discover_linkedin_people.py]] — evidence: `static_import`
- [[scripts__health_check_career_pages|scripts/health_check_career_pages.py]] — evidence: `static_import`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `static_import`

## Related tests

- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `LINKEDIN_EMAIL`
- `LINKEDIN_PASSWORD`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

