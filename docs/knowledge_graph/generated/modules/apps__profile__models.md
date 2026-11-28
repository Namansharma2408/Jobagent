---
kind: source-module
source_path: apps/profile/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 064e8c3e1e67aa0c89bb265a01add67c037cb3f8159a52ef85af8a5f78795dd9
---

# apps/profile/models.py

> Canonical applicant-fact models. One authoritative database (Django ``default``). Each factual concept has one canonical row per (applicant_id, canonical_key, context). History and conflicts are separate tables and never serve as runtime truth.

Generated structural note. Source file is authoritative: `apps/profile/models.py` (sha256 `064e8c3e1e67aa0c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/models.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6489 bytes |
| Source sha256 | `064e8c3e1e67aa0c89bb265a01add67c037cb3f8159a52ef85af8a5f78795dd9` |

## Entry points

- `ApplicantFact` (public_class, line 13)
- `ApplicantFactHistory` (public_class, line 60)
- `FactConflict` (public_class, line 78)
- `ProfileQuestionStatus` (public_class, line 99)
- `ProfileDocument` (public_class, line 130)

## Classes

- `ApplicantFact` (line 13) — inherits models.Model
  - methods: `__str__`, `python_value`
- `ApplicantFactHistory` (line 60) — inherits models.Model — Append-only audit of canonical fact changes. Never read as truth.
- `FactConflict` (line 78) — inherits models.Model — Persistent unresolved conflict requiring human review.
- `ProfileQuestionStatus` (line 99) — inherits models.Model — DB-backed questionnaire workflow state. Answers live in ApplicantFact.
- `ProfileDocument` (line 130) — inherits models.Model — Canonical document metadata. File bytes stay in existing storage.

## Functions

- None.

## Data model

- `ApplicantFact` — django model, table `profile_applicantfact`
- `ApplicantFactHistory` — django model, table `profile_applicantfacthistory`
- `FactConflict` — django model, table `profile_factconflict`
- `ProfileQuestionStatus` — django model, table `profile_questionstatus`
- `ProfileDocument` — django model, table `profile_document`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__profile__adapter|apps/profile/adapter.py]] — evidence: `static_import`
- [[apps__profile__management__commands__profile_facts|apps/profile/management/commands/profile_facts.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[scripts__complete_profile_facts|scripts/complete_profile_facts.py]] — evidence: `static_import`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `static_import`

## Related tests

- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

