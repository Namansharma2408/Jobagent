---
kind: source-module
source_path: apps/pacing/linkedin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 9d280a6a33cfc93549ddd85543cb02a925060e557b59060b30dd8bd0a412088c
---

# apps/pacing/linkedin.py

> LinkedIn safety handling. Detects restriction/verification/captcha/challenge signals and forces an immediate, non-retryable human handoff. No bypass logic: detection only ever stops automation.

Generated structural note. Source file is authoritative: `apps/pacing/linkedin.py` (sha256 `9d280a6a33cfc935…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/linkedin.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4598 bytes |
| Source sha256 | `9d280a6a33cfc93549ddd85543cb02a925060e557b59060b30dd8bd0a412088c` |

## Entry points

- `LinkedInEvent` (public_class, line 15)
- `LinkedInSignal` (public_class, line 81) — via `dataclass(frozen=True)`
- `LinkedInProtectionError` (public_class, line 86)
- `classify_linkedin_text` (public_function, line 101)
- `classify_linkedin_url` (public_function, line 118)
- `check_linkedin_page` (public_function, line 126)
- `assert_linkedin_allowed` (public_function, line 140)
- `redact_secrets` (public_function, line 157)

## Classes

- `LinkedInEvent` (line 15) — inherits str, Enum
- `LinkedInSignal` (line 81)
- `LinkedInProtectionError` (line 86) — inherits RuntimeError — Raised when a LinkedIn protection signal is observed. Automation must stop, state must be persisted, and the user must be notified. It is never retryable automatically.
  - methods: `__init__`

## Functions

- `classify_linkedin_text(text: str)` (line 101)
- `classify_linkedin_url(url: str)` (line 118)
- `check_linkedin_page(*, url: str='', text: str='', status_code: int | None=None)` (line 126)
- `assert_linkedin_allowed(*, url: str='', text: str='', status_code: int | None=None)` (line 140) — Raise LinkedInProtectionError when a protection signal appears.
- `redact_secrets(text: str)` (line 157) — Strip cookies/tokens/passwords from a log line.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__pacing__handoff|apps/pacing/handoff.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `static_import`

## Related tests

- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

