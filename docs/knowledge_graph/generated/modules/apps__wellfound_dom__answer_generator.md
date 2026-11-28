---
kind: source-module
source_path: apps/wellfound_dom/answer_generator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 004abeeb8488d56529c6b948d124855f379e02eb18bcac57142319304f9de81a
---

# apps/wellfound_dom/answer_generator.py

> Retrieval-augmented answer generator for Wellfound application questions. Pipeline per question:: classify_question -> retrieve_evidence -> (exact-match reuse | generate) -> validate_answer -> AnswerResult Ground rules: - Facts come from retrieval only: ``KnowledgeStore.retrieve``, ``apps.profile.services.get_value``, ``config/profile.json`` and ``config/knowledge.json``. Nothing is invented. - A…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/answer_generator.py` (sha256 `004abeeb8488d565…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/answer_generator.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 51191 bytes |
| Source sha256 | `004abeeb8488d56529c6b948d124855f379e02eb18bcac57142319304f9de81a` |

## Entry points

- `AnswerResult` (public_class, line 54) — via `dataclass`
- `AnswerRequest` (public_class, line 75) — via `dataclass`
- `classify_question` (public_function, line 228)
- `retrieve_evidence` (public_function, line 377)
- `sanitize_llm_draft` (public_function, line 538)
- `build_candidate_strengths` (public_function, line 567)
- `build_company_interest_answer` (public_function, line 664)
- `validate_answer` (public_function, line 772)
- `build_answer_request` (public_function, line 866)
- `validate_answer_gate` (public_function, line 901)
- `generate_answer` (public_function, line 1096)

## Classes

- `AnswerResult` (line 54) — Outcome of answering a single application question.
- `AnswerRequest` (line 75) — Structured input for one answer-generation request. Only the fields needed for that question travel to the model — never the whole page, sidebar text, or unrelated jobs.

## Functions

- `classify_question(question: str)` (line 228) — Map a free-text question to an answer category. Uses keyword rules first, then falls back to the canonical fact mapping in :mod:`apps.knowledge.question_mapping` so skill / location / employment ques…
- `_load_json_file(path: Path)` (line 282)
- `_fact_keys_for(question: str)` (line 340)
- `_profile_service_values(fact_keys: list[str])` (line 358) — Read canonical facts via the DB-backed profile service (best effort).
- `retrieve_evidence(question: str, job: dict[str, Any] | None=None)` (line 377) — Collect retrieval-grounded evidence for ``question``. Sources, in order: 1. ``KnowledgeStore.retrieve`` (trusted stored answers; exact canonical/normalized matches score 100/90). 2. ``apps.profile.se…
- `sanitize_llm_draft(draft: str)` (line 538) — Remove a trailing sign-off block (greeting/sign-off/name lines). Only the tail (last 3 lines) is touched; body content is never altered. Returns the cleaned draft, stripped.
- `build_candidate_strengths(snapshot: dict[str, Any], profile_facts: dict[str, Any])` (line 567) — Human-readable candidate summary for company-interest answers. Reads as prose ("Software Developer at Ecera Systems, skilled in Python, TypeScript, ..."), never a raw fact dump ("Python (2), C++ (3)"…
- `_words(text: str)` (line 603)
- `_truncate_words(text: str, max_words: int)` (line 607)
- `_jd_detail(jd_evidence: str, max_chars: int=220)` (line 616) — First substantive sentence-ish slice of the JD (no fabrication).
- `_fit_sentence(sent: str, max_chars: int)` (line 643) — Trim to max_chars at a word boundary (never mid-word).
- `_candidate_strength(candidate_evidence: str, max_chars: int=220)` (line 652)
- `build_company_interest_answer(company: str, role: str, jd_evidence: str, candidate_evidence: str, char_limit: int=1000)` (line 664) — Build a 3-part company-interest answer (motivation + detail + contribution). Part 1 (motivation): why the ``role`` is a fit for the candidate. Part 2 (company detail): a detail drawn ONLY from ``jd_e…
- `_role_covered(role: str, answer_lower: str)` (line 756) — True when the answer names the role (exact or token-covered). "Founding Backend Engineer" covers "Founding Backend & AI Systems Engineer" because every significant role token appears; a completely di…
- `validate_answer(answer: str, question: str, company: str='', role: str='', char_limit: int=1000, *, grounded_in_evidence: bool=False)` (line 772) — Check an answer for grounding, format and length problems. Returns ``(ok, reasons)`` where ``reasons`` lists every failed check (empty when ``ok`` is True). Checks: - non-empty; company/role names pr…
- `_canonical_job_context(job: dict[str, Any] | None)` (line 858)
- `build_answer_request(question: str, job: dict[str, Any] | None=None, char_limit: int=1000, evidence: dict[str, Any] | None=None)` (line 866) — Build the structured, minimal input for one question.
- `validate_answer_gate(answer: str, request: AnswerRequest, *, candidate_claims: list[str] | None=None)` (line 901) — Deterministic gate between generation and form filling. Returns (verdict, codes). Only ``PASS`` may proceed automatically; ``REVIEW_REQUIRED``/``REJECT`` must never be silently submitted.
- `_meaningful(value: Any)` (line 1015)
- `_render_fact_value(value: Any, category: str, evidence: dict[str, Any])` (line 1025) — Render a stored fact as a natural answer for its question category.
- `_factual_answer_from_evidence(evidence: dict[str, Any])` (line 1076) — Compose a deterministic answer purely from retrieved evidence.
- `generate_answer(question: str, job: dict[str, Any] | None=None, char_limit: int=1000, llm_provider: Any | None=None, *, mistral_only: bool=False)` (line 1096) — Answer one application question; never fabricate. - Retrieval ``score >= 90`` -> reuse the approved stored answer (``source="exact_match"``). - ``company_interest`` (and long-form ``experience`` / ``…

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[apps__wellfound_dom__job_context|apps/wellfound_dom/job_context.py]] — evidence: `static_import`
- [[apps__wellfound_dom__llm_policy|apps/wellfound_dom/llm_policy.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`
- [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `static_import`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `static_import`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `test_reference`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `test_reference`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

