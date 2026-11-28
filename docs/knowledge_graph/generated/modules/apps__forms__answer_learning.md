---
kind: source-module
source_path: apps/forms/answer_learning.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 21b0a81378fc850025ecc1399217e4f9bf16de97359650df3b8a193fe49458ff
---

# apps/forms/answer_learning.py

> Turn a human (HITL) answer into reusable answer memory. Before this module, a Telegram answer was saved on the ``PendingUserQuestion`` row and never read again, so the same question was asked on every application. ``learn_from_user_answer`` now records it in two places: 1. The cross-run verified-answer cache (``AnswerCache``) — exact question memory, consulted by ``DynamicFormRunner`` right after…

Generated structural note. Source file is authoritative: `apps/forms/answer_learning.py` (sha256 `21b0a81378fc8500…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/answer_learning.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6182 bytes |
| Source sha256 | `21b0a81378fc850025ecc1399217e4f9bf16de97359650df3b8a193fe49458ff` |

## Entry points

- `learn_from_user_answer` (public_function, line 60)
- `learn_from_pending_question` (public_function, line 139)

## Classes

- None.

## Functions

- `_resolve_option_index(answer: str, options: list[str])` (line 36) — Telegram allows replying with an option number; store the label.
- `_intent_value(intent_name: str, answer: str)` (line 46) — Validate the answer shape for an intent and return (value, value_type).
- `learn_from_user_answer(question: str, answer: str, *, answer_type: str='text', options: list[str] | str | None=None, applicant_id: str='default')` (line 60) — Persist a HITL answer as reusable memory. Returns what was stored.
- `learn_from_pending_question(pending_question: Any)` (line 139) — Convenience wrapper for a saved ``PendingUserQuestion`` row.

## Imports (first-party)

- [[apps__forms__intents|apps/forms/intents.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__answer_cache|apps/knowledge/resolution/answer_cache.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__telegram_poll|apps/notifications/management/commands/telegram_poll.py]] — evidence: `static_import`
- [[apps__notifications__webhook|apps/notifications/webhook.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

