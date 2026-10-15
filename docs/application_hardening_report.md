# Production-Hardening Report — Job Application Engine (30-Flow Follow-Up)

Date: 2026-10-09. Evidence: `data/application_hardening_dryrun/`
(3 controlled dry-runs), `tests/test_application_hardening.py` (35 tests),
prior evidence under `data/application_exploration/`.

## A. Audit findings / files inspected

Reviewed (reader agents + direct inspection): `apps/applications/worker.py`
(116 lines, thin idempotent orchestrator), `apps/forms/scanner.py` (dialog
auto-scope is LinkedIn-centric; iframe support was exploration-only),
`engine.py` + `dynamic.py` (resolve→validate→execute→verify loop, LLM only
for required fields, 60 s/app budget), `executor.py` / `verifier.py`
(three-layer read-back already existed), `exploration/iframe_scan.py` +
`runner.py` (scan-only iframe, `DocumentScopeScanner` shim), `pacing/
state_machine.py` (UNKNOWN_SUBMISSION_STATE has no edge back to QUEUED —
correct), `discovery/queue.py` (claim/release/recovery sound),
`knowledge/*` (AnswerCache dormant, `_llm_cache` per-runner, ASK_USER parks
consent/EEO/sourcing), `config/profile.json` (portfolio "", no
referral_source, all EEO null, no consent policies). No real ATS providers
exist yet (`providers/` = base + fake) — the ATS path is the
exploration runner + DynamicFormRunner.

Failure→file map: GH iframe fill → `scanner.py`/`executor.py` (page-only);
Lever dialog-blind → `scanner.py` dialog heuristics + `easy_apply.py`;
Ashby lazy render → `dynamic.py` readiness (Easy-Apply-only); `scan_ms=0` →
`exploration/runner.py:380`; 103 unresolved → `answering_policy.py` +
missing profile data; untested uploads → `executor.py` (existed, unused
live); 65 s fill median → dormant caches.

## B. Files created / modified

- `apps/forms/scanner.py`: `classify_frame_url`, `find_application_frame`
  (challenge frames excluded), `scan_frame` (shared normalizer + frame
  provenance in field metadata), `_document_scope_extract`,
  dialog-blind→document fallback in `_bulk_extract`, `snapshot.scope`,
  `type_attr` locator fix (typeless inputs no longer emit `[type='text']`).
- `apps/forms/executor.py`: `scope=` (Frame) support in `fill`/`_radio`/
  `_combobox`, `_pause` helper, valueless-`<option>` select fix (was
  selecting the placeholder).
- `apps/forms/verifier.py`: `scope=` passthrough.
- `apps/forms/dynamic.py`: `run(..., scope=)`, `_scan_scope`, auto frame
  selection, `_wait_for_form_ready` (bounded condition wait + one scroll
  probe), verified-answer cache wiring (L0a + store-on-verify).
- `apps/forms/engine.py`: `process(..., scope=)` passthrough.
- `apps/forms/validator.py`: `readiness_report()` (required detected/
  answered/verified/unresolved, errors, unsupported, ready bool).
- `apps/forms/resolver.py`: EEO decline-to-answer, `consent_policies`
  lookup, `referral_source`→`job_source` fallback, narrowed portfolio
  aliases (bare "website" removed), new `referral_source` aliases matching
  observed questions.
- `apps/knowledge/resolution/answer_cache.py`: v2 context-scoped keys,
  sensitivity exclusion (consent/legal/EEO/sourcing never cached),
  confidence floor 0.9, `invalidate()`.
- `apps/applications/readiness.py` (new): `readiness_gate`,
  `render_review`, per-job `approve`/`is_approved` ledger.
- `apps/applications/exploration/`: `iframe_scan.py` delegates to shared
  production primitives; `runner.py` fills iframe forms in frame scope,
  `scan_ms` measured at the real scan, stale failure label fixed,
  `DocumentScopeScanner` retained as thin alias.
- `config/profile.json`: `referral_source`, `consent_policies`,
  `decline_demographic_questions` (false = leave optional EEO unanswered).
- `tests/test_application_hardening.py` (new, 35 tests, real Chromium,
  inline fixtures, no external sites).

## C. Greenhouse iframe results

Fixture: outer page + srcdoc application iframe + stub challenge/main
frames — classification, selection (app frame chosen, challenge never),
`scan_frame` + `engine.process(scope=frame)` fill + verify, mismatch
detection. Live dry-run job 331 (Airbnb): **19 fields, 9 filled in-frame**
(previously 0, FILL_SKIPPED), unresolved = exactly the 4 policy questions
(how-heard, privacy policy, non-compete, AI attestation — correctly
withheld). `submitted=false`, failure label now OK.

## D. Lever scanner-scope results

Dialog-blind fallback promoted into `_bulk_extract` (empty dialog scope →
explicit document scope, logged + counted, no field duplication since it
only fires on empty). Fixture: cookie-banner dialog + outside form →
found via `dialog_fallback`; proper dialog still scopes (site search
excluded). Live dry-run job 1371: OK, 60 fields, 12 filled,
`scan_scope_adapter=true`. GH/Ashby/LinkedIn suites unaffected.

## E. Ashby render synchronization results

`_wait_for_form_ready`: `wait_for_function` form-mount signal (3 s bound)
+ single scroll probe + rescan; durations recorded separately
(`render_wait_ms`, `scroll_probe_ms`). Fixtures: immediate / 800 ms
delayed / scroll-mounted all detected; absent form → clean
"no fields detected". `scan_ms` bug fixed (GH 444 ms, Lever 471 ms;
was 0). Live dry-run job 1002: OK, 13 fields, **5 filled** (was 4).

## F. Field-type support matrix

Verified on fixtures (detect→label→read→fill→read-back→telemetry):
text/email/phone/number/date/url/textarea/select/radio/checkbox = SUPPORTED
(strict equality read-back; mismatch detected). Combobox = PARTIAL (live
option harvest at fill; scan-time options empty). File = SUPPORTED on
fixtures (`set_input_files` + presence verify; missing file → fail).
Custom valueless-`<option>` selects fixed. Hidden = skipped by scanner;
conditional = emergent via multi-pass rescan (fixture: country→city
revealed and filled); iframe-contained = SUPPORTED via frame scope;
challenge iframes = never interacted (excluded by classification).

## G. Answer-policy / ontology improvements

Precedence now: profile deterministic → consent-policy exact match →
EEO-decline (optional + preference + decline option present) →
referral→job_source (option-validated downstream) → knowledge → LLM
(required, ordinary only) → unresolved→HITL. Provenance: every answer
carries source/confidence/reason (`PROFILE`/1.0 for policy answers).
Withheld by design: non-compete, AI attestations, unpolicied consent,
unpreferred EEO. `decline_demographic_questions` defaults false
(applicant flips it to auto-decline where offered).

## H. Resume/cover-letter upload results

Fixture: real `set_input_files` on temp PDF → executor ok + verifier
presence-true; missing path → clean fail. Live: inventory only
(29/30 flows have inputs; GH resume required + cover optional, Lever 1,
Ashby 2–3 with accept lists). No files attached to live forms in this
round; no resume bytes in logs/artifacts. Next: controlled attach
dry-run with the configured `config/resume.pdf`.

## I. Conditional-field / validation results

Conditional fixture passes (city appears post-country, filled pass 2).
`readiness_report()`: required detected/answered/verified/unresolved +
errors + unsupported + ready bool — a form is not "validated" by absence
of errors. Required consent without policy → `ready=false` (tested).

## J. Before-and-after timing

- `scan_ms`: 0 → 444/471 ms (now measures the real scan).
- Fill: GH-iframe 0→9 fields; Ashby 4→5 filled.
- Answer cache: cold 2.5 s vs warm 2.3 s on fixtures (no LLM there);
  production win = skipping repeat LLM calls (~5–30 s each) for ordinary
  required questions across applications. LLM budget unchanged (60 s/app).
- Median total per flow ~30–140 s (LLM-bound on policy questions).

## K. Test results

- New `test_application_hardening.py`: **35 passed** (real Chromium).
- Related suites: exploration 10, dry-run 6, worker/matrix/ATS/
  engine/readiness/external ≈ **115 passed**; broader chunks: 253 +
  452 + 200 + 152 + 7 + 22 + 24 + 24 passed.
- Pre-existing, unrelated failures (modules import nothing I changed):
  `test_people_cli.py::test_config_file_exists_and_defaults_are_safe`
  (config default drift) and one `test_people_store` observation test.

## L. Controlled dry-run results (per provider)

- Greenhouse job 331: FORM_IN_IFRAME, 19 fields, 9 filled, 4 policy
  unresolved, submitted=false.
- Lever job 1371: READY_FOR_SUBMISSION, 60 fields, 12 filled,
  unresolved=["Yes, I consent"], submitted=false. (Job 1370 hit a
  transient `Page.goto` 30 s timeout → TIMEOUT failure recorded, claim
  released to QUEUED, no state corruption.)
- Ashby job 1002: READY_FOR_SUBMISSION, 13 fields, 5 filled,
  submitted=false. No submit path exercised anywhere (none exists
  for ATS).

## M. Remaining blockers / unsupported controls

1. GH recaptcha + Coinbase bot wall: detect-only, manual review.
2. Upload *attach* on live forms untested (inventory only).
3. Combobox scan-time options empty (live harvest only).
4. Review-button detection is page-scoped (frame flows complete via
   unresolved==0 instead).
5. No ATS submit path exists — controlled pilot submission is NOT yet
   possible; needs provider `apply()` + approval-gated submit + live
   confirmation check.

## N. Safety / state-machine verification

- Dry-runs structurally submit-free (asserted in tests; no ATS submit
  code exists). Approval ledger rejects bulk ("all") approvals.
- Readiness gate: duplicates, UNKNOWN outcomes, claim-ownership,
  URL mismatch, unverified-required, missing docs, held declarations
  all block (tested).
- State machine, queue, idempotency untouched; DB after all runs:
  1636 jobs, **0 SUBMITTED, 0 held claims, 0 unknown**.
- Secrets audit: no credential/token logging in new code (masked
  logging reused); new dry-run artifacts PII-clean (0 hits).

## O. Exact next implementation step

Controlled upload-attach dry-run: extend the hardening fixtures to a
live-provider attach (Lever `resume-upload-input`, single job,
`config/resume.pdf` only), asserting accept-extension match + UI
presence evidence + `submitted=false` + readiness report showing the
document attached — then applicant flips
`decline_demographic_questions` / adds `portfolio` + `consent_policies`
entries, and only then design the approval-gated provider `apply()`.
