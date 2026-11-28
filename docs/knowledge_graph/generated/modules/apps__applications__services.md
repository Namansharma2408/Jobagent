---
kind: source-module
source_path: apps/applications/services.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 56c290bcf904bf3c47f5da08adeec4a9a078538dfdaa5a31932acff6c76d862c
---

# apps/applications/services.py

> Service layer for application lifecycle and human-in-the-loop workflow. Provides shared functions for both the application runner and the Telegram webhook so that pending question creation, answer handling, and application state management are consistent across both code paths. The JobAgent itself is synchronous, but some Django execution environments may have an asyncio event loop active on the…

Generated structural note. Source file is authoritative: `apps/applications/services.py` (sha256 `56c290bcf904bf3c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/services.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13075 bytes |
| Source sha256 | `56c290bcf904bf3c47f5da08adeec4a9a078538dfdaa5a31932acff6c76d862c` |

## Entry points

- `ResumeCheckpoint` (public_class, line 38) — via `dataclass`
- `mark_application_ready_to_resume` (public_function, line 271)
- `mark_application_waiting_for_user` (public_function, line 279)
- `request_user_answer` (public_function, line 287)
- `request_user_answer_auto_token` (public_function, line 346)
- `handle_user_answer` (public_function, line 384)

## Classes

- `ResumeCheckpoint` (line 38) — Safe checkpoint for resuming application execution after HITL. Never serialize live Playwright objects.

## Functions

- `_run_db_operation(func: Callable[[], T])` (line 57) — Run a synchronous Django ORM operation safely. Normally the operation runs directly in the current thread. When an asyncio event loop is active in the current thread, the operation is moved to a dedi…
- `_mark_application_ready_to_resume_db(application_id: int)` (line 114) — Database implementation for mark_application_ready_to_resume().
- `_mark_application_waiting_for_user_db(application_id: int)` (line 125) — Database implementation for mark_application_waiting_for_user().
- `_request_user_answer_db(application_id: int, question_token: str, question_text: str, answer_type: str, options: list | None=None, application_question_field_id: str | None=None)` (line 136) — Database implementation for request_user_answer().
- `_handle_user_answer_db(pending_question: PendingUserQuestion, raw_answer: str)` (line 205) — Database implementation for handle_user_answer().
- `mark_application_ready_to_resume(application_id: int)` (line 271) — Mark an application as READY_TO_RESUME.
- `mark_application_waiting_for_user(application_id: int)` (line 279) — Mark an application as WAITING_FOR_USER.
- `request_user_answer(application_id: int, question_token: str, question_text: str, answer_type: str, options: list | None=None, application_question_field_id: str | None=None)` (line 287) — Create a pending HITL question. This function intentionally remains synchronous because the existing application agent calls it synchronously. When called while an asyncio event loop is active, the D…
- `request_user_answer_auto_token(application_id: int, question_text: str, answer_type: str, options: list | None=None, application_question_field_id: str | None=None, *, max_retries: int=5)` (line 346) — Create a pending question with a collision-safe token.
- `handle_user_answer(pending_question: PendingUserQuestion, raw_answer: str)` (line 384) — Persist an answer and mark the application READY_TO_RESUME. This remains a synchronous public API. When called while an asyncio event loop is active, all Django ORM work is executed in a dedicated wo…

## Imports (first-party)

- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__configs__services|apps/configs/services.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__telegram_poll|apps/notifications/management/commands/telegram_poll.py]] — evidence: `static_import`
- [[apps__notifications__webhook|apps/notifications/webhook.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

