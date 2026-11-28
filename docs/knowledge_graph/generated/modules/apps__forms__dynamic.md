---
kind: source-module
source_path: apps/forms/dynamic.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: a6431442083be441975111786c99d2ce769b2c69a44ac1b94a96acddea191158
---

# apps/forms/dynamic.py

Generated structural note. Source file is authoritative: `apps/forms/dynamic.py` (sha256 `a6431442083be441…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/dynamic.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 67160 bytes |
| Source sha256 | `a6431442083be441975111786c99d2ce769b2c69a44ac1b94a96acddea191158` |

## Entry points

- `FormRunResult` (public_class, line 153) — via `dataclass`
- `DynamicFormRunner` (public_class, line 230)

## Classes

- `FormRunResult` (line 153)
- `DynamicFormRunner` (line 230) — Stable scan -> resolve -> validate -> execute -> rescan loop. Required fields: - Must be resolved. - May use LLM fallback (with structured pipeline). - Block completion if unresolved. Optional fields…
  - methods: `__init__`, `set_scanner_hints`, `set_resolver_hints`, `_record_scan_reason`, `_llm_cache_key`, `_get_cached_llm`, `_set_cached_llm`, `_cache_options_sig`, `_get_verified_answer`, `_store_verified_answer`, `_fact_lookup`, `_field_option_labels`, `_resolve_by_intent`, `_intent_precedence`, `_key_picker`, `_resolve_by_key_picker`, `_resolve_with_pipeline`, `_resolve`, `_resolve_optional`, `_record_unknown`, `_optional_fill_candidates`, `_mark_verified_fields`, `_is_frame_scope`, `_scan_scope`, `_wait_for_form_ready`, `run`

## Functions

- `_should_log_performance()` (line 34) — Check if performance logging is enabled.
- `_pending_key(question: str)` (line 61)
- `_load_pending_seen()` (line 65)
- `_append_pending_question(question: str, kind: str, reason: str, options: list[str] | None=None)` (line 100) — Append one unanswered question to the pending-questions file.
- `_unresolved_signature(self, fields: list[FormField])` (line 161) — Signature of unresolved live field state. Unlike the structural scanner signature, this includes current values and checked state so normal input filling counts as progress.
- `_is_middle_name_question(field)` (line 194) — True for any middle-name/initial question. The applicant profile has no middle name, so these questions must never be answered — not from cache, not from deterministic aliases ("middle name" contains…
- `_is_identity_question(field)` (line 208) — True for first/last/full/middle name identity questions. Identity answers are single-source-of-truth profile facts. A stale cross-run cache must never outrank live deterministic resolution for these…
- `_signature(fields)` (line 1696) — Structural form signature. Covers identity/kind/required/visibility/enabled/checked state and option shape — but NOT field values, so ordinary typing does not read as a structural DOM mutation (no fi…

## Imports (first-party)

- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__context_pack|apps/forms/context_pack.py]] — evidence: `static_import`
- [[apps__forms__country_resolver|apps/forms/country_resolver.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__intents|apps/forms/intents.py]] — evidence: `static_import`
- [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `static_import`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__answer_cache|apps/knowledge/resolution/answer_cache.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`
- [[apps__observability__field_trace|apps/observability/field_trace.py]] — evidence: `static_import`
- [[apps__observability__pii|apps/observability/pii.py]] — evidence: `static_import`
- [[apps__profile__adapter|apps/profile/adapter.py]] — evidence: `static_import`
- [[apps__profile__models|apps/profile/models.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[scripts__run_form_fixtures|scripts/run_form_fixtures.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `PENDING_QUESTIONS_FILE`
- `PERFORMANCE_DEBUG`

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

