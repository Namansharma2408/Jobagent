---
kind: source-module
source_path: apps/profile/services.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 5771bac3f59bfbd584e44ae666b20618670b9e0996d86698ed4ae74ac82f2c5e
---

# apps/profile/services.py

> Single database-backed fact service. No hardcoded paths, no file fallback. All consumers (dashboard, worker, FormEngine, resolver, readiness, CLI, questionnaire) read/write through this service against the Django ``default`` database configured in settings.

Generated structural note. Source file is authoritative: `apps/profile/services.py` (sha256 `5771bac3f59bfbd5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/services.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10151 bytes |
| Source sha256 | `5771bac3f59bfbd584e44ae666b20618670b9e0996d86698ed4ae74ac82f2c5e` |

## Entry points

- `ConflictError` (public_class, line 51)
- `get_fact` (public_function, line 55)
- `get_value` (public_function, line 63)
- `is_verified` (public_function, line 70)
- `set_fact` (public_function, line 74)
- `old_provenance` (public_function, line 215)
- `invalidate_dependent_cache` (public_function, line 231)

## Classes

- `ConflictError` (line 51) — inherits Exception

## Functions

- `_priority(prov: str)` (line 47)
- `get_fact(applicant_id: str, key: str, context: str='')` (line 55)
- `get_value(applicant_id: str, key: str, context: str='')` (line 63)
- `is_verified(fact: ApplicantFact | None)` (line 70)
- `set_fact(*, applicant_id: str=DEFAULT_APPLICANT, key: str, value: Any, value_type: str, context: str='', provenance: str, confidence: float=1.0, verification_status: str | None=None, verified_by: str | None=None, dependencies: list | None=None, source_reference: str | None=None, valid_from: str | None=None, valid_to: str | None=None, changed_by: str='', reason: str='', allow_overwrite_verified: bool=False)` (line 74) — Create/update canonical fact. Returns (fact, outcome). Outcomes: created | updated | unchanged | conflict_queued. - Never overwrites a verified fact with lower-priority provenance unless allow_overwr…
- `old_provenance(fact: ApplicantFact)` (line 215)
- `_bump_question_status(applicant_id: str, fact_key: str)` (line 223)
- `invalidate_dependent_cache(fact_key: str)` (line 231) — Best-effort invalidation of the derived file/memory answer cache.

## Imports (first-party)

- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__answer_cache|apps/knowledge/resolution/answer_cache.py]] — evidence: `static_import`
- [[apps__profile__aliases|apps/profile/aliases.py]] — evidence: `static_import`
- [[apps__profile__models|apps/profile/models.py]] — evidence: `static_import`
- [[apps__profile__validation|apps/profile/validation.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
- [[apps__applications__management__commands__archive_old_applications|apps/applications/management/commands/archive_old_applications.py]] — evidence: `static_import`
- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__profile__importer|apps/profile/importer.py]] — evidence: `static_import`
- [[apps__profile__management__commands__profile_facts|apps/profile/management/commands/profile_facts.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[scripts__complete_profile_facts|scripts/complete_profile_facts.py]] — evidence: `static_import`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `static_import`

## Related tests

- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

