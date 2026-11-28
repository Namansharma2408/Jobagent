---
kind: source-module
source_path: apps/knowledge/answering_policy.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: fea61756a577000a004c9f14691f34d02a51e1b284c0ec8ce38da5c55b828e3c
---

# apps/knowledge/answering_policy.py

> Candidate Truth, Answering Policy & Knowledge Architecture contract. Implements §§5-14, 17-19, 25-27 of the operating contract: - AnswerMode (AUTO_FILL / VERIFY / ASK_USER / JOB_CONTEXT / DO_NOT_ANSWER) - Evidence hierarchy + confidence policy - Answer provenance model - Contradiction detection (semantic, not string-based) - Pre-submission safety gate - Sensitive / legal routing - No-experience p…

Generated structural note. Source file is authoritative: `apps/knowledge/answering_policy.py` (sha256 `fea61756a577000a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/answering_policy.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24736 bytes |
| Source sha256 | `fea61756a577000a004c9f14691f34d02a51e1b284c0ec8ce38da5c55b828e3c` |

## Entry points

- `AnswerMode` (public_class, line 24)
- `AnswerStatus` (public_class, line 32)
- `ApplicationFieldStatus` (public_class, line 42)
- `confidence_for_source` (public_function, line 64)
- `may_auto_submit` (public_function, line 81)
- `AnswerProvenance` (public_class, line 99) — via `dataclass`
- `detect_sensitive` (public_function, line 151)
- `classify_answer_mode` (public_function, line 257)
- `resolve_location_context` (public_function, line 333)
- `answer_location_question` (public_function, line 369)
- `normalize_tech` (public_function, line 412)
- `has_experience` (public_function, line 418)
- `rank_projects_for_technology` (public_function, line 451)
- `detect_fact_contradiction` (public_function, line 470)
- `SafetyGateResult` (public_class, line 518) — via `dataclass`
- `safety_gate` (public_function, line 532)

## Classes

- `AnswerMode` (line 24) — inherits str, Enum
- `AnswerStatus` (line 32) — inherits str, Enum
- `ApplicationFieldStatus` (line 42) — inherits str, Enum
- `AnswerProvenance` (line 99)
  - methods: `to_dict`
- `SafetyGateResult` (line 518)
  - methods: `to_status`

## Functions

- `confidence_for_source(source: str)` (line 64)
- `may_auto_submit(confidence: float, *, derived_or_contextual: bool=False, has_contradiction: bool=False, is_sensitive: bool=False)` (line 81) — §14 auto-submit threshold.
- `detect_sensitive(question: str)` (line 151)
- `classify_answer_mode(question: str, *, field_kind: str='', required: bool=True)` (line 257) — Classify a question into exactly one answer mode (§6). Order matters: DO_NOT_ANSWER > ASK_USER(sensitive/dynamic) > JOB_CONTEXT > VERIFY(explicit) > AUTO_FILL(allowlisted facts only) > VERIFY (defaul…
- `resolve_location_context(question: str)` (line 333) — Return canonical location context for a question (§3).
- `answer_location_question(question: str)` (line 369) — Return (answer, context, confidence) for a location question.
- `normalize_tech(name: str)` (line 412)
- `has_experience(technology: str)` (line 418) — None = unknown (route to VERIFY); False = no experience (§8).
- `rank_projects_for_technology(technology: str)` (line 451)
- `detect_fact_contradiction(new_key: str, new_value: Any, existing: dict[str, Any])` (line 470) — Return a description if new fact contradicts active facts, else None. Context-aware: Bhilai (current) vs Kurukshetra (permanent) is VALID. Same-namespace conflicts (two current employers) are contrad…
- `safety_gate(*, question: str, answer: str | None, answer_mode: AnswerMode, confidence: float, has_source: bool, contradicts_higher_fact: bool=False, is_time_sensitive_static: bool=False, is_company_specific: bool=False, company_matches: bool=True, allowed_options: list[str] | None=None, numbers_supported: bool=True, dates_supported: bool=True)` (line 532) — Deterministic validation pass before submitting (§13).

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__resolution_service|apps/knowledge/resolution/resolution_service.py]] — evidence: `static_import`
- [[apps__knowledge__truth_resolver|apps/knowledge/truth_resolver.py]] — evidence: `static_import`
- [[scripts__migrate_truth_contract|scripts/migrate_truth_contract.py]] — evidence: `static_import`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `static_import`

## Related tests

- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

