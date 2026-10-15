# Application Exploration Report — 30 ATS Flows (Greenhouse / Lever / Ashby)

Date: 2026-10-08/09 (UTC). Artifacts root: `data/application_exploration/`
(exploration runs `20261008T205331Z` GH, `20261008T210115Z` + `20261008T221352Z`
Lever, `20261008T222141Z` Ashby; older Greenhouse smoke/adapter runs superseded).

## 1. Methodology & safety

- Read-only exploration: the runner (`apps/applications/exploration/runner.py`)
  has **no submit capability** — no locator for the final submit button is ever
  built, and every flow ends with `SUBMISSION_SKIPPED`, `submitted=false`.
  Enforced by `tests/test_application_exploration.py::test_exploration_has_no_submit_capability`
  plus a run-end `submitted_any=False` assertion in `explore_applications.py`.
- Reveal policy (`reveal.py`): conservative triggers only — Apply/Next/Back by
  accessible name, FINAL_SUBMIT regex guard. Challenge pages (`CHALLENGE_TERMS`)
  are recorded, never interacted with. Iframes are scanned, never clicked.
- Browser: existing persistent profile (`data/browser_profile`) reused via a
  per-flow context factory; no profile changes made by exploration.
- Lifecycle: jobs `claim_specific` → explore → `release(QUEUED)`; failures never
  change job state. Post-run DB check: 1636 jobs total, **0 SUBMITTED**,
  0 held claims, 0 `submission_unknown`, 271 QUEUED (10 GH + 10 Lever + 251 Ashby).
- Per-job artifact bundle: `result.json`, `metadata.json`, `navigation.json`,
  `timeline.jsonl`, `recon.json`, `forms/{fields_prefill,fields_postfill,
  questions.jsonl,steps,conditional,uploads,validation,frames}.json`,
  `network.jsonl`, `console.jsonl`, `dom/*.html`, `screenshots/`.
- Privacy: URLs redacted at capture (`redact_url`), headers stripped, DOM
  snapshots PII-scrubbed (`scrub_pii`). A post-run audit found and fixed two
  leaks: Greenhouse live email-validator fetches `?address=<email>` (PII query
  key allowlist extended) and filled values in post-fill DOM (341 files
  re-scrubbed; 0 PII hits remaining).

## 2. Coverage — 30/30 flows

| Provider | Flows | Forms found | OK | Failure classes |
|---|---|---|---|---|
| Greenhouse | 10 (jobs 291,315,330,331,338,339,340,341,377,1915) | 9/10 | 1 | 8 UNSUPPORTED_CONTROL (iframe), 1 HUMAN_REVIEW_REQUIRED (bot wall) |
| Lever | 10 (jobs 1370–1378,1381) | 10/10 | 10 | — |
| Ashby | 10 (9 OpenAI + 1 Snowflake; jobs 1002–1019,1629) | 10/10 | 10 | — |

Submitted in any flow: **none** (`submitted=false` on all 30).

## 3. Form detection & reveal

- Greenhouse: 1 direct board form (Sourcegraph, 26 fields, 8 filled,
  READY_FOR_SUBMISSION); 8 `boards.greenhouse.io` postings reveal an
  **iframe-hosted application** after clicking "Apply Now" in a new tab
  (iframe schema 20–21 fields extracted scan-only, fill skipped → stage
  FORM_IN_IFRAME); 1 Coinbase posting behind a "Just a moment..." bot wall
  (HUMAN_REVIEW_REQUIRED, no interaction).
- Lever: form present on landing in all 10, but the shared `FormScanner` sees
  0 controls — the form lives in a same-origin modal **dialog outside the
  scanner's scope**, compounded by an `hcaptcha` iframe. Fix: document-scope
  adapter (`document_scan_fields` + `DocumentScopeScanner`, `scan_scope_adapter`
  recorded on all 10 Lever flows) → 54–60 fields detected, 11–12 filled,
  READY_FOR_SUBMISSION in all 10.
- Ashby: `/application` pages render **0 forms at load** (CSR mount ~3 s + lazy
  mount on scroll). Scroll probe + rescan finds 13–15 fields; 9/10 labelled
  `form_immediately_present` (render won the race), 1/10 `no_form_no_trigger`
  resolving the prior "Ashby 0 fields" finding. New `scroll_reveal` label added
  for this pattern going forward.
- Time-to-form medians: Ashby 1157 ms, Greenhouse 919 ms, Lever 924 ms
  (post-adapter); navigation median 2.35 s.

## 4. Fields, questions, validation

- Fields detected: **896 total** — Ashby 133 (avg 13.3), Greenhouse 188
  (avg 18.8), Lever 575 (avg 57.5). Fields filled: 169 (Ashby 42, GH 8, Lever 119).
- Questions recorded: **830** (`questions.jsonl`), unresolved rate **12.4 %**
  (103/830). Zero unresolved-required on Ashby; GH 31, Lever 10.
- Top ontology gaps (`ontology_gaps.json`): EEO/veteran/disability blocks
  (`gender`, `veteran_status`, `race`, veteran/disability selects — 7–10× each),
  consent checkboxes (`yes_i_consent` 10×, privacy-policy attestations 8×),
  sourcing (`how_did_you_hear_about_this_job` 8×), non-compete disclosure (8×),
  AI-usage attestation (3×), portfolio URL (10×, optional).
- Uploads: detected in 29/30 flows (GH 2 inputs incl. cover letter, Lever 1,
  Ashby 2–3); record-only, no files attached. Multi-step: none of the 30
  required paging (all single-page; `steps_explored`=1; zero Next-clicks needed —
  Lever's final button is the guarded submit). Conditional: deltas captured,
  no blocking conditionals observed. Validation: 0 blocking errors surfaced;
  20/30 flows report unresolved-required (consent/EEO), hence
  `validation_passed=false` without blocking.
- Iframes: 28/30 jobs have non-main frames with controls — 8 GH application
  iframes (unsupported for fill) + 10 Lever hcaptcha iframes + ATS embed
  patterns on Ashby. Shadow DOM: 0 jobs. Redirect chains >1 hop: 8 flows
  (all same-host ATS routing).

## 5. Discovery filter experiments (24 runs, `20261008T203855Z/filter_experiments.json`)

8 experiments × 3 providers (keyword, keyword+remote, keyword+onsite,
location USA, country UK, employment full-time, department eng, max-results 25):
**6725 found → 1894 matched** (dry-run, nothing persisted). Keyword+remote
narrows Greenhouse 171 → 19 matched vs 36 unfiltered; department/employment
filters behave consistently across ATS adapters.

## 6. Gaps → priorities

**P0**
1. Greenhouse iframe fill: 8/10 GH flows stop at FORM_IN_IFRAME. Options: (a)
   Playwright `frame_locator` fill inside the same-origin application iframe
   (scan-only rule must be narrowed to *captcha/challenge* iframes), or (b)
   follow the iframe `src` as a first-class application URL.
2. Consent/attestation ontology: `yes_i_consent`, privacy-policy checkboxes,
   AI-usage attestation, non-compete disclosure — required, currently
   unresolved (GH 31 + Lever 10 unresolved-required). Needs explicit
   policy-backed answers, not LLM guesses.

**P1**
3. EEO block strategy: gender/race/veteran/disability selects unresolved 7–10×
   each — decide decline-to-answer defaults vs profile sourcing.
4. `FormScanner` dialog scope: the Lever blindness (dialog + hcaptcha iframe)
   is papered over by the document-scope adapter; promote the adapter into the
   shared scanner.
5. `how_did_you_hear_about_this_job` + `portfolio_url`: high-frequency optionals
   worth first-class profile answers.

**P2**
6. Ashby render timing: scroll/wait probing works but is timing-sensitive;
   add explicit wait-for-form-mounted signal.
7. `scan_ms` instrumentation reads 0 (timing bug in `_scan_fill_steps`);
   fill dominates wall-clock (median 65 s, driven by the 60 s/app LLM budget
   on required fields) — budget is working as designed, keep.
8. Upload path: 29/30 flows have file inputs; resume/cover-letter attach flow
   is unexplored (record-only by design so far).

**P3**
9. Challenge-page taxonomy: 1 Cloudflare-style wall observed; expand
   `CHALLENGE_TERMS` + retry-later queue state.
10. Ashby diversity: QUEUED pool was OpenAI-heavy (187 OpenAI / 64 Snowflake,
    0 Linear — Linear jobs score below the 75 production threshold); revisit
    sampling when the pool diversifies.

## 7. Verification

- `tests/test_application_exploration.py` + `test_application_dry_run.py`:
  **16 passed** (submit-block, conservative reveal, redaction incl. new PII
  keys, schema, failure taxonomy, timeline, iframe-only, scroll/wait probes,
  challenge detection).
- ATS adapter suites (`test_ats_greenhouse/lever/ashby`): **43 passed**.
- Aggregate reports: `data/application_exploration/{provider_comparison,
  ontology_gaps,control_gaps}.json` (deduped to newest artifact per
  provider+job; field counts reconcile 133+188+575=896).
- DB integrity re-verified after all runs: 0 SUBMITTED, 0 claims held,
  0 unknown, no duplicate jobs created (total stable at 1636).
