---
kind: source-module
source_path: apps/forms/resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 400a6bf729280f53abdf15f89a7e21c0f4240d7dcae37a5d4a306a69c9594eba
---

# apps/forms/resolver.py

Generated structural note. Source file is authoritative: `apps/forms/resolver.py` (sha256 `400a6bf729280f53…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/resolver.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 69951 bytes |
| Source sha256 | `400a6bf729280f53abdf15f89a7e21c0f4240d7dcae37a5d4a306a69c9594eba` |

## Entry points

- `normalize` (public_function, line 1008)
- `deterministic_answer` (public_function, line 1221)
- `is_generative_question` (public_function, line 2062)
- `FormResolver` (public_class, line 2081)

## Classes

- `_null_stage` (line 88)
  - methods: `__enter__`, `__exit__`
- `FormResolver` (line 2081)
  - methods: `__init__`, `deterministic`, `resolve`

## Functions

- `_unrecorded_technologies(text: str, skill_exp)` (line 40) — Technologies named in ``text`` with no recorded years (> 0).
- `_whole_years(value, text: str, field)` (line 60) — Years as a floored whole number unless the question asks for decimals.
- `_alias_pattern(alias: str)` (line 73)
- `normalize(value: object)` (line 1008)
- `_matches(text: str, alias: str)` (line 1014)
- `_db_fact_value(key: str)` (line 1046) — Canonical DB-first lookup. Returns None when unavailable/unresolved. Never raises: resolver must fail open to the next source during migrations, tests without DB, or legacy call sites.
- `_profile_value(key: str, profile: dict[str, Any])` (line 1070)
- `_yes_no(value: str | None)` (line 1126) — Map configured booleans to yes/no answers. Profile booleans surface as "True"/"False" strings. LinkedIn yes/no controls (radios/selects/checkboxes/text) expect literal yes/no — answering "False" woul…
- `_canonical(value: str)` (line 1155)
- `_default_answer(field: FormField, profile: dict[str, Any])` (line 1163)
- `deterministic_answer(field: FormField, profile: dict[str, Any], timing_ctx: TimingContext | None=None)` (line 1221) — Resolve only from trusted deterministic profile data. Never invent an answer.
- `_normalize_phone_country_code(value: str | None)` (line 1244) — Normalize phone country code: strip '+' and return digits only. Ensures exact matching: +91 -> 91, +591 -> 591. Never matches +591 when looking for +91.
- `_normalize_phone_number(value: str | None, country_code: str | None=None)` (line 1262)
- `_deterministic_inner(field: FormField, profile: dict[str, Any])` (line 1298)
- `is_generative_question(field: FormField)` (line 2062)

## Imports (first-party)

- [[apps__application_intelligence__resume__jd_skills|apps/application_intelligence/resume/jd_skills.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`
- [[apps__observability__field_trace|apps/observability/field_trace.py]] — evidence: `static_import`
- [[apps__profile__aliases|apps/profile/aliases.py]] — evidence: `static_import`
- [[apps__profile__models|apps/profile/models.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__questions__classifier|apps/application_intelligence/questions/classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__normalizer|apps/application_intelligence/questions/normalizer.py]] — evidence: `static_import`
- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__resolver|apps/external_applications/google_forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `static_import`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `test_reference`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `JOBAGENT_PROFILE_LEGACY_FALLBACK`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

