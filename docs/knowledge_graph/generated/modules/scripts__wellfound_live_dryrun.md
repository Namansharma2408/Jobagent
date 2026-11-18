---
kind: source-module
source_path: scripts/wellfound_live_dryrun.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 3da25ce1ef28975c6c5053b90ae31c9c0ee28a0cd8abd4c98fd3aa8c0c671f71
---

# scripts/wellfound_live_dryrun.py

> Live Wellfound application dry-run with visible browser + Mistral. Dry-run contract (fail-closed): - Mode is always dry_run. --allow-submit does not exist here. - The final submit button is NEVER clicked by automation. - No application-submission HTTP API request is issued. - No LinkedIn messages / connection requests are sent. - The browser is left OPEN on the filled form for human inspection, t…

Generated structural note. Source file is authoritative: `scripts/wellfound_live_dryrun.py` (sha256 `3da25ce1ef28975c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/wellfound_live_dryrun.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 77321 bytes |
| Source sha256 | `3da25ce1ef28975c6c5053b90ae31c9c0ee28a0cd8abd4c98fd3aa8c0c671f71` |

## Entry points

- `parse_args` (public_function, line 56)
- `check_mistral` (public_function, line 128)
- `check_openrouter` (public_function, line 177)
- `select_llm` (public_function, line 220)
- `check_opencode` (public_function, line 276)
- `pick_job` (public_function, line 382)
- `mandatory_browser_context` (public_function, line 445) — via `contextmanager`
- `looks_like_challenge` (public_function, line 458)
- `extract_job_details` (public_function, line 484)
- `validate_job_identity` (public_function, line 711)
- `find_apply_cta` (public_function, line 778)
- `open_application_form` (public_function, line 794)
- `scan_fields` (public_function, line 985)
- `scan_fields_scoped` (public_function, line 995)
- `list_candidate_jobs` (public_function, line 1049)
- `visit_and_verify` (public_function, line 1192)
- `install_submission_guard` (public_function, line 1282)
- `guard_verified` (public_function, line 1296)
- `main` (public_function, line 1307)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `parse_args()` (line 56)
- `check_mistral(model_override: str | None=None)` (line 128) — Single small test request. Returns status dict; never raises.
- `check_openrouter(model_override: str | None=None)` (line 177) — Single small test request against OpenRouter. Never raises.
- `select_llm(args)` (line 220) — Return (status_dict, provider_name). Fallbacks are explicit and logged, never silent: Mistral -> OpenRouter -> OpenCode CLI.
- `check_opencode(model_override: str | None=None)` (line 276) — Single small test request via the OpenCode CLI. Never raises.
- `_applied_canonicals()` (line 348)
- `pick_job(job_url: str | None, job_id: str | None)` (line 382)
- `mandatory_browser_context(headless: bool=False)` (line 445) — Launch the MANDATORY Chrome profile browser context. All browser operations must use the operator's main Chrome profile configured via JOBAGENT_BROWSER_USER_DATA_DIR and JOBAGENT_BROWSER_PROFILE_DIRE…
- `looks_like_challenge(page)` (line 458)
- `extract_job_details(page)` (line 484) — Condition-based extraction of title/company/description from live page. The JD is scoped to the "About the job" section only. Wellfound renders company-sidebar boilerplate ("Visa Sponsorship: Not Ava…
- `_slug_has_senior_token(slug: str)` (line 673)
- `_title_has_senior_token(title: str)` (line 683)
- `_numeric_job_id(url_or_id: str | None)` (line 692) — Canonical numeric id from a Wellfound URL or external job id.
- `_url_slug(url: str | None)` (line 702)
- `_word_tokens(text: str)` (line 707)
- `validate_job_identity(expected: dict, live_url: str | None, live_title: str | None, live_company: str | None)` (line 711) — Validate the live page still describes the expected job record. Checks (in order): navigation actually landed on a Wellfound job page, canonical numeric job id agreement, URL-slug senior-role agreeme…
- `find_apply_cta(page)` (line 778)
- `open_application_form(page, outdir: Path, max_field_rounds: int=3)` (line 794) — Click Apply and classify the outcome. Returns dict with kind + fields. kinds: "form" (Wellfound-hosted inputs found), "external" (company site), "login_required", "disabled" (Apply CTA present but no…
- `_parse_scan_result(raw: object)` (line 970) — Split a scan payload into (fields, scoped_to_dialog). Accepts the ``{scoped, controls}`` shape and, for back-compat, a bare list (treated as unscoped).
- `scan_fields(page)` (line 985) — Visible-field scan restricted to the application dialog when present. Returns ``(fields, scoped)`` via :func:`scan_fields_scoped`; this wrapper keeps the plain list return for callers that don't care.
- `scan_fields_scoped(page)` (line 995) — Scan fields, scoped to the open application dialog when one exists.
- `list_candidate_jobs(limit: int=12, return_stats: bool=False)` (line 1049) — Top eligible Wellfound jobs from DB, pre-screened (no applied, http URL). Selection (``--limit``) and submission (``--max-jobs``) are independent: - ``limit`` caps how many *eligible* candidates this…
- `_log_selection_stats(stats: dict)` (line 1173) — Print the independent selection/submission counters for this run.
- `visit_and_verify(page, job: dict, timeout_ms: int=45000)` (line 1192) — Navigate to the job page, return (updated_job, challenge_marker). Playwright navigation/extraction errors propagate to the caller, which must handle them per candidate (retry/abort policy) instead of…
- `_log_fit_evidence(dec)` (line 1263) — Log the exact text behind sponsorship / experience decisions.
- `install_submission_guard(context, guard_fn)` (line 1282) — Install network interception. Returns True only when installed. Fail-closed: any installation error returns False and the caller must abort before opening an application form.
- `guard_verified(stats: dict)` (line 1296) — True when interception provably observed traffic (handler ran).
- `main()` (line 1307)

## Imports (first-party)

- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]] — evidence: `static_import`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[apps__wellfound_dom__company_linkedin|apps/wellfound_dom/company_linkedin.py]] — evidence: `static_import`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `static_import`

## Dependents

- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `DISPLAY`
- `MISTRAL_MODEL`
- `OPENROUTER_MODEL`

Config/data paths:
- `config/profile.json`
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

