---
kind: source-module
source_path: apps/applications/application.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: fc13e981397b28c8d170f4440062482c69848a6099cf5d54c38574ef0766c3a1
---

# apps/applications/application.py

Generated structural note. Source file is authoritative: `apps/applications/application.py` (sha256 `fc13e981397b28c8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/application.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 98675 bytes |
| Source sha256 | `fc13e981397b28c8d170f4440062482c69848a6099cf5d54c38574ef0766c3a1` |

## Entry points

- `ApplicationResult` (public_class, line 48) — via `dataclass`
- `DeterministicApplicationAgent` (public_class, line 60)

## Classes

- `ApplicationResult` (line 48)
- `DeterministicApplicationAgent` (line 60) — High-level application workflow controller. This class is responsible only for: JOB_DETAILS ↓ EASY APPLY ↓ APPLICATION_FORM ↓ REVIEW ↓ SUBMITTED All form-specific intelligence is delegated to FormEng…
  - methods: `__init__`, `_result`, `run`, `_field_is_empty`, `_treat_as_required`, `_plan_unanswerable`, `_ask_human`, `_resume_radio_state`, `_ensure_resume_uploaded`, `_looks_like_error`, `_inline_form_errors`, `_validation_stop`, `_discard_application`, `_page_job_header`, `_job_description_text`, `_selection_decision`, `_prepare_resume`, `_set_job_context`, `_record_intelligence_outcome`, `_reset`, `_validate_state_preconditions`, `_wait_for_readiness`, `_transition_state`, `_update_state`, `_handle_job_details`, `_verify_application_form_loaded`, `_daily_limit_text`, `_handle_form`, `_safe_next`, `_safe_review`, `_safe_submit`, `_next_key`, `_wait_transition`, `_handle_review`, `_validated_application_id`

## Functions

- `_new_question_token()` (line 2810)
- `_hitl_answer_shape(field)` (line 2822) — Map a form control to the HITL answer type and option labels. Choice controls now carry their options, so the human sees the real choices and the answer can be replayed into the same control.
- `_send_telegram_hitl_question(pending_question_id: int, application_id: int)` (line 2850) — Send a HITL question to the authorized Telegram user. This function is normally called after the pending question has been persisted, often through ``transaction.on_commit``. Args: pending_question_i…

## Imports (first-party)

- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
- apps/applications/__init__.py — evidence: `static_import`
- [[apps__applications__application_method|apps/applications/application_method.py]] — evidence: `static_import`
- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__job_policy|apps/applications/job_policy.py]] — evidence: `static_import`
- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `static_import`
- [[apps__browser__state|apps/browser/state.py]] — evidence: `static_import`
- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__notifications__telegram_client|apps/notifications/telegram_client.py]] — evidence: `static_import`
- [[apps__observability__code_stats|apps/observability/code_stats.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__boards__ats_board|apps/jobboards/boards/ats_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[dryrun_job|dryrun_job.py]] — evidence: `static_import`
- [[scripts__collect_form_data|scripts/collect_form_data.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `static_import`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `static_import`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `static_import`
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `static_import`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `test_reference`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `test_reference`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `test_reference`
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `test_reference`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `test_reference`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `name_heuristic`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `TELEGRAM_ALLOWED_USER_ID`

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

