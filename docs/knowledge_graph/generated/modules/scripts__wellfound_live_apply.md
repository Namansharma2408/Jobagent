---
kind: source-module
source_path: scripts/wellfound_live_apply.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 52a2917acb42237472fcfe85d2550db999a9181516f0fd94012679f7359aa2f4
---

# scripts/wellfound_live_apply.py

> Live Wellfound REAL application submitter (sends applications). Real-submit contract (fail-closed): - Requires --confirm-submit AND (interactive ENTER confirmation showing the exact job + exact answers, unless --no-pause is also given with the flag — the flag alone is the explicit human authorization). - Submits ONLY when: job eligible live, form is Wellfound-hosted AND dialog-scoped, every REQUI…

Generated structural note. Source file is authoritative: `scripts/wellfound_live_apply.py` (sha256 `52a2917acb422374…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/wellfound_live_apply.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 48326 bytes |
| Source sha256 | `52a2917acb42237472fcfe85d2550db999a9181516f0fd94012679f7359aa2f4` |

## Entry points

- `parse_args` (public_function, line 63)
- `decide_submission_outcome` (public_function, line 138)
- `classify_candidate_error` (public_function, line 178)
- `should_abort_batch` (public_function, line 192)
- `save_candidate_diagnostics` (public_function, line 197)
- `summarize_batch` (public_function, line 237)
- `log_batch_summary` (public_function, line 296)
- `submit_application` (public_function, line 329)
- `main` (public_function, line 358)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `_load_dryrun()` (line 51)
- `parse_args()` (line 63)
- `_form_success_visible(page)` (line 119)
- `_dialog_open(page)` (line 130)
- `decide_submission_outcome(clicked: bool, success_text: str | None, dialog_open: bool)` (line 138) — Map click + confirmation evidence to (status, outcome, verified). - A click is NOT proof; a network request is NOT proof. - ``confirmed`` (status ``applied``) requires visible success text. - ``unkno…
- `classify_candidate_error(exc: BaseException)` (line 178) — Map a per-candidate exception to (reason_code, retryable, unexpected). - Playwright timeouts are expected + transient -> retryable once. - Other Playwright errors are expected but deterministic -> sk…
- `should_abort_batch(consecutive_unexpected: int)` (line 192) — True when unexpected failures indicate a global integrity problem.
- `save_candidate_diagnostics(page, outdir: Path, tag: str, extra: dict | None=None)` (line 197) — Best-effort screenshot + URL snapshot for a skipped candidate. Never raises. ``extra`` carries sanitized reason/identity context only (no secrets; job pages are public).
- `summarize_batch(results: list[dict], *, shortlisted: int=0)` (line 237) — Aggregate independent selection/submission counters for the run log. Every count is derived, never fabricated: identity/context exclusions come from recorded per-candidate reasons, submission outcome…
- `log_batch_summary(summary: dict, selection_stats: dict | None=None)` (line 296) — Print the independent run counters (selection vs submission).
- `submit_application(page, outdir: Path, net: dict)` (line 329) — Click the submit control once. Never retries the click.
- `main()` (line 358)

## Imports (first-party)

- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[apps__wellfound_dom__company_linkedin|apps/wellfound_dom/company_linkedin.py]] — evidence: `static_import`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `static_import`
- [[apps__wellfound_dom__job_context|apps/wellfound_dom/job_context.py]] — evidence: `static_import`
- [[apps__wellfound_dom__llm_policy|apps/wellfound_dom/llm_policy.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `DISPLAY`

Config/data paths:
- `config/profile.json`
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

