---
kind: source-module
source_path: apps/applications/application_method.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 3dd127b29cd1c65084c306beacc865ded00ca4a6a12234f6e5b6d962b9fa8de5
---

# apps/applications/application_method.py

> Application-method detection for LinkedIn job detail pages. Determines HOW a job can be applied to before the application agent commits to a workflow: EASY_APPLY LinkedIn native Easy Apply button present EXTERNAL_APPLY "Apply on company website" style external link NO_APPLY_BUTTON detail page loaded, no apply control found JOB_UNAVAILABLE closed / removed / no-longer-accepting job AUTH_REQUIRED r…

Generated structural note. Source file is authoritative: `apps/applications/application_method.py` (sha256 `3dd127b29cd1c650…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/application_method.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15851 bytes |
| Source sha256 | `3dd127b29cd1c65084c306beacc865ded00ca4a6a12234f6e5b6d962b9fa8de5` |

## Entry points

- `MethodVerdict` (public_class, line 35) — via `dataclass`
- `classify_unavailable` (public_function, line 87)
- `classify_auth_state` (public_function, line 94)
- `is_easy_apply_signal` (public_function, line 106)
- `is_external_apply_signal` (public_function, line 114)
- `detect_application_method` (public_function, line 222)

## Classes

- `MethodVerdict` (line 35)

## Functions

- `_has_term(text: str, terms)` (line 76)
- `classify_unavailable(body_text: str)` (line 87) — Return the matched closed-job term, or None.
- `classify_auth_state(url: str)` (line 94) — AUTH_REQUIRED / CHECKPOINT from URL, else None.
- `is_easy_apply_signal(text: str, aria: str)` (line 106)
- `is_external_apply_signal(text: str, aria: str, tag: str='a')` (line 114) — Tight matcher for external apply links. Similar-job cards are also anchors whose text contains the job title/company/location (long, multi-line). They must never match: text-based matching therefore…
- `_scan_controls(page)` (line 141) — Single pass over visible controls. Returns (easy_candidate, external_candidate). Easy Apply is only ever matched on BUTTON/role=button elements — similar-job cards are anchors and must never match. E…
- `detect_application_method(page, *, timeout_ms: int=8000)` (line 222) — Inspect a LinkedIn job detail page and classify the apply path. Detection priority: 1. Security/auth state 2. Job unavailable 3. Easy Apply 4. Explicit external application 5. No apply button Easy Ap…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `name_heuristic`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

