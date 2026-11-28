---
kind: source-module
source_path: apps/applications/job_policy.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 4530da32c10d89558312394dffe59df45cd2a96077281dffd9b054eeb0c2243b
---

# apps/applications/job_policy.py

> Which jobs are worth applying to, decided before Easy Apply opens. Deterministic rules from the operator's targeting answers (2026-11-29): * **Level** — titles above the candidate's level (senior, staff, lead, principal, architect, manager, head, director, VP, chief) are skipped. "Member of Technical Staff" is a level-neutral title and is kept. * **Experience asked** — up to ``max_years_required`…

Generated structural note. Source file is authoritative: `apps/applications/job_policy.py` (sha256 `4530da32c10d8955…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/job_policy.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14602 bytes |
| Source sha256 | `4530da32c10d89558312394dffe59df45cd2a96077281dffd9b054eeb0c2243b` |

## Entry points

- `PolicyDecision` (public_class, line 109) — via `dataclass`
- `load_policy` (public_function, line 115)
- `title_above_level` (public_function, line 130)
- `job_country` (public_function, line 168)
- `role_family_ok` (public_function, line 191)
- `bad_terms` (public_function, line 253)
- `evaluate` (public_function, line 266)

## Classes

- `PolicyDecision` (line 109)

## Functions

- `load_policy(path: Path | None=None)` (line 115)
- `title_above_level(title: str)` (line 130)
- `job_country(location: str)` (line 168) — The country a location string names; None when unknown or global.
- `role_family_ok(title: str)` (line 191) — Why the title is outside the target role families, or None.
- `_geography(location: str, jd_text: str, settings: dict)` (line 207)
- `_language(jd_text: str, settings: dict)` (line 231)
- `bad_terms(jd_text: str)` (line 253) — The first unacceptable-terms phrase, ignoring negated mentions ("we never charge a placement fee") and benefits ("unpaid leave").
- `evaluate(*, title: str, location: str='', jd_text: str='', fit: dict | None=None, settings: dict | None=None)` (line 266) — Decide whether to apply. ``fit`` is a ``FitReport.as_dict()``.

## Imports (first-party)

- [[apps__application_intelligence__resume__jd_skills|apps/application_intelligence/resume/jd_skills.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__forms__intents|apps/forms/intents.py]] — evidence: `static_import`
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `static_import`

## Related tests

- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `JOBAGENT_AUTOMATION_CONFIG`

Config/data paths:
- `config/automation.yaml`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

