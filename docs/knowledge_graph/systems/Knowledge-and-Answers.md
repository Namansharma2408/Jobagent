---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Knowledge and answers

Where a form answer comes from, and the rule that the system must never
invent a personal fact.

## The layering

```
Question
   │
   ▼
apps.knowledge.truth_resolver.resolve_truth()      ← the truth contract
   │  1. normalize          6. deterministic rules
   │  2. classify           7. candidate answer
   │  3. semantic match     8. contradiction validator
   │  4. candidate facts    9. confidence validator
   │  5. app/job context   10. answer-mode policy
   ▼
Resolution
   │
   ├── deterministic path   apps.forms.resolver.FormResolver
   ├── rules                apps.knowledge.rules.engine.RuleEngine
   ├── hybrid retrieval     apps.knowledge.resolution.hybrid_retriever
   ├── optional LLM fallback apps.knowledge.resolution.ollama_v2
   └── cache                apps.knowledge.resolution.answer_cache
```

## Modules

| Module | Role |
| --- | --- |
| `apps/knowledge/core.py` | `KnowledgeCore` — the unified facade over facts, entities, rules, derived answers, semantic mappings, learning, curation and analytics |
| `apps/knowledge/truth_resolver.py` | `resolve_truth(question)` — the deterministic truth-first pipeline |
| `apps/knowledge/knowledge.py` | `KnowledgeBase` — the human-editable `config/knowledge.json` store. `answers` is authoritative; manual edits should use `source = "user"` |
| `apps/knowledge/store.py` | `KnowledgeStore` — the persistent answer store, with an explicit distinction between *trusted* answers (profile-derived, manually supplied) and *generated* answers |
| `apps/knowledge/facts/store.py` | `FactStore` — the canonical fact store with provenance, types and versioning. `create_fact_from_profile()` and `load_profile_into_fact_store()` seed it from `profile.json` |
| `apps/knowledge/facts/provenance.py` | `ProvenanceTracker` — the fact change audit trail |
| `apps/knowledge/rules/engine.py` | `RuleEngine`, `Rule`, `BaseRule`, `RuleRegistry` — deterministic rules are pure functions over fact values |
| `apps/knowledge/rules/` | `authorization`, `country`, `date`, `derived`, `experience`, `profile` rule sets |
| `apps/knowledge/resolution/resolution_service.py` | `ResolutionService` — BM25 + embedding retrieval with metadata filters and scored reranking |
| `apps/knowledge/resolution/hybrid_retriever.py` | `BM25Index` + `HybridRetriever` — `combined = w1*embedding + w2*bm25 + w3*metadata_bonus`, deterministic ordering |
| `apps/knowledge/resolution/answer_cache.py` | `AnswerCache` — with `is_sensitive(question)`: a sensitive answer is always re-derived, never cached |
| `apps/knowledge/resolution/ollama_v2.py` | `StructuredLLMResolver` — JSON-schema output, strict validation, bounded retries, profile and knowledge contradiction checks |
| `apps/knowledge/resolution/{hybrid_search,semantic,llm_resolver,ollama}.py` | The older/parallel retrieval paths |
| `apps/knowledge/answering_policy.py` | `may_auto_submit(confidence, ...)` — whether an answer may be used automatically |
| `apps/knowledge/mappings/` | `semantic.py`, `patterns.py` — question and option semantic mappings |
| `apps/knowledge/question_mapping.py` | Question ↔ answer-type mapping |
| `apps/knowledge/compilation/` | The question-ontology compiler (`compiler`, `rules`, `normalize`, `pipeline`, `report`, `validate`) |
| `apps/knowledge/learning/learning_pipeline.py` | Learning from resolution outcomes |
| `apps/knowledge/analytics/` | Inventory, quality, conflicts, drift, gaps, health, curation, snapshots, orphans, usage |
| `apps/knowledge/db/` | The SQLAlchemy engine, models and repositories |
| `apps/graph/models.py` | `CandidateEntity`, `CandidateFact`, `CandidateRelationship` — the candidate truth graph |
| `apps/questions/models.py` | The question bank (`questions`, `question_aliases`, `question_keywords`), `managed = False` |
| `apps/profile/services.py` | The single database-backed fact service. **No hardcoded paths, no file fallback** |
| `apps/profile/importer.py` | Safe import/reconcile of file facts into canonical DB facts (`audit` / `dry_run` / `apply` / `verify` modes) |
| `apps/llm/` | `mistral.py`, `openrouter.py`, `opencode_provider.py` — the LLM providers; `llm_router.py` is **not** wired in (see [[docs/knowledge_graph/KNOWN_ISSUES]] #K2) |
| `apps/interview_bank/` | Offline interview question seeding |

## The form-answer layers (2026-11-28, ADR-0008)

`DynamicFormRunner._resolve_with_pipeline` (`apps/forms/dynamic.py`)
tries, in order:

1. middle-name guard → country resolver;
2. **intent precedence/veto** — compensation intents answer first
   (unit-aware); qualified questions (EUR/USD/hourly, fixed salary,
   stipend, excluding internships) are refused here and go to HITL;
3. `FormResolver.resolve` — legacy English alias tables + knowledge
   retrieval;
4. verified-answer cache (exact question; now fed by HITL answers);
5. **intent layer** `apps/forms/intents.py` — multilingual
   intent+slot → canonical fact, formatted by code;
6. **LLM key picker** `apps/forms/llm_key_picker.py`. On by default
   since 2026-11-29, with Mistral first and local Ollama as the fallback.
   - It returns only an existing namespaced fact key, or a willingness
     label (→ Yes, choice fields only, same guard as
     `intents._NOT_WILLINGNESS`).
   - It runs only for questions the intent rules do not recognise and
     that no qualifier vetoes. Years and age questions need a number;
     date questions need a date.
   - Sent to Mistral: the question, its options and the fact key names.
     Values are never sent.
   - When Mistral fails, `primary_failed()` is set. The current
     application finishes on Ollama, and `main.run_board` then stops the
     run.
   - Measured on 145 held questions (Ollama fallback, because Mistral
     returned HTTP 402): 13 answered and 12 correct by key; the remaining
     wrong case (age → date of birth) is now blocked. Tests disable it via
     `JOBAGENT_LLM_KEY_PICKER=0` in `tests/conftest.py`;
7. legacy LLM fallback (disabled) → unresolved → HITL.

HITL answers are fed back by `apps/forms/answer_learning.py` from all
three answer paths (`webhook.py`, `telegram_poll.py`,
`services.handle_user_answer`). All unresolved required fields of a step
are asked in one batch (`application.py:_hitl_answer_shape`).

**Operator answer rules (2026-11-29).** These intents are in
`FORMAT_SENSITIVE_INTENTS`, so they answer (or veto) before the legacy
resolver:

| Intent | Answer |
| --- | --- |
| `current_ctc` | `compensation.current_ctc`; 0 is a valid answer (not employed) |
| `last_drawn` | `compensation.last_drawn_monthly_inr`, monthly or annualised (LPA / INR) |
| `expected_ctc` | free text → `compensation.expected_ctc_text` ("Negotiable"); numeric or unit-asked → `compensation.expected_ctc` (LPA) |
| `total_years` | "work / professional / industry / employment / paid" → `experience.total_years`; otherwise `experience.developer_years` (student and freelance development included) |
| `referral_source` | the board the application is made on (`job.board`) |
| `sponsorship` | country from the question, else `job.country`: Yes outside the home country, No at home; unknown country → veto |
| `work_authorization` | Yes only for the home country; "work … without sponsorship" is this intent |
| `willingness` | choice/checkbox "are you comfortable / willing / open / able …" → Yes, unless the question states a fact (degree, years, authorisation) or terms (salary, unpaid, fee) |

Whole-number years round 0 < y < 1 up to 1 (intents and
`resolver._whole_years`). `job.*` keys are per-job context the agent sets
on the runner (`DeterministicApplicationAgent._set_job_context`), not
facts.

Learned canonical keys: `experience.years.<skill>`,
`language.<lang>.level`, `language.<lang>.scale_<n>`,
`skill_rating.<skill>.scale_<n>`.

## The candidate truth graph

Three tables, all owned by `apps/graph/models.py` and mirrored in the
SQLAlchemy schema:

- `candidate_entities` — the entities a fact can be about.
- `candidate_facts` — a fact about an entity, with provenance.
- `candidate_relationships` — entity-to-entity relationships.

`apps/knowledge/facts/store.py` is the JSON-backed canonical fact store
(`config/facts.json`) with `FactSource`, `FactStatus`, `FactType`,
`FactProvenance` and explicit supersession (`FactStore.supersede`).
`apps/profile/services.py` is the database-backed equivalent, used by
the dashboard, the worker, the `FormEngine`, the resolver, the readiness
gate, the CLI and the questionnaire.

**Two fact stores exist.** `apps/profile/services.py` explicitly says it
has no file fallback; `apps/knowledge/facts/store.py` is file-backed.
Which one a caller uses determines where the fact is read from — check
before assuming.

## The truth contract

`apps/knowledge/truth_resolver.py` is explicit about the rule: *"Never
invents personal facts."*

The normal application path now disables LLM extraction and answer
generation by default. It uses deterministic extraction, profile/knowledge
resolution and approved templates; if those cannot answer a required field,
the field remains unresolved for human review. LLM support remains available
only to callers that explicitly opt in.

The pipeline, in order: normalize → classify (`AnswerMode`) → semantic
question match → candidate facts → application/job context →
deterministic rules → candidate answer → contradiction validator →
confidence validator → answer-mode policy.

The contradiction validators live in
`apps/knowledge/resolution/ollama_v2.py`:
`_check_profile_contradiction` and `_check_knowledge_contradiction`. A
candidate that contradicts a known fact is rejected rather than returned.

`apps/knowledge/answering_policy.py:may_auto_submit(confidence, ...)`
decides whether a resolved answer may be used automatically or must wait
for a human.

## The answer cache

`apps/knowledge/resolution/answer_cache.py`:

- `is_sensitive(question)` — a sensitive answer must always be
  re-derived, never cached.
- `AnswerCache.get` / `put` / `invalidate`.

Identity questions have an extra guard in
`apps/forms/dynamic.py`: `_is_identity_question(field)` — first / last /
full / middle name answers are single-source-of-truth profile facts, and
a stale cross-run cache must never override them. `_is_middle_name_question`
is stricter still: the profile has no middle name, so such a question
must never be answered at all — not from cache, not from the LLM.

## Question bank

`apps/questions/models.py` is a faithful Django port of the SQLAlchemy
tables in `apps/knowledge/db/models.py`. The tables are `managed = False`
and pinned to their legacy names so Django shares `data/jobagent.db`
with the SQLAlchemy layer without rewriting its schema.

`apps/interview_bank/` seeds interview questions offline.

## Human-in-the-loop

When the deterministic path cannot answer a question, the answer comes
from a human, not from a guess:

1. `apps/applications/services.py:request_user_answer(...)` creates a
   `PendingUserQuestion` and marks the application `WAITING_FOR_USER`.
2. `ResumeCheckpoint` captures the serializable state — never live
   Playwright objects.
3. `apps/notifications/telegram_client.py` sends the question to the
   authorized Telegram chat.
4. `apps/notifications/webhook.py:telegram_webhook` receives the answer,
   verifying the secret token, the sender identity and the answer type.
5. `apps/notifications/models.py:TelegramUpdate` records one row per
   inbound `update_id` — the transport-level idempotency key.
6. `handle_user_answer(...)` persists the answer and marks the
   application `READY_TO_RESUME`.

Telegram is the only transport — see [[docs/knowledge_graph/decisions/ADR-0003]].

## Profile facts

`python manage.py profile_facts audit|reconcile|questions|validate|health`

`apps/profile/importer.py` has four modes:

| Mode | Behaviour |
| --- | --- |
| `audit` | Read-only scan |
| `dry_run` | Preview, no writes |
| `apply` | Transactional, idempotent |
| `verify` | Row counts + coverage + spot checks |

`apps/profile/services.py:set_fact()` returns one of `created`,
`updated`, `unchanged`, `conflict_queued` and **never overwrites a
conflicting value silently** — it queues the conflict
(`profile_factconflict`) for reconciliation.

## Related

- [[docs/knowledge_graph/DATA_MODEL]] — the stores.
- [[docs/knowledge_graph/systems/Applications]] — where the answers are consumed.
- [[docs/knowledge_graph/EXECUTION_FLOWS]] Flow 5 — the HITL round trip.
- [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S14 — personal data handling.
