# Live Lever Upload Validation + Approval-Gated Design

Date: 2026-10-09. No submission implemented or executed in this phase.

## A. Files inspected and changed

Inspected: `apps/forms/executor.py` (`_file`: existence-only check,
`set_input_files`, `el.files` presence verify — no accept/size/readability
check, no async wait, no UI confirmation, hidden inputs filtered out by
`_locator` visibility gate), `apps/forms/verifier.py` (FILE = presence of
ANY file, no basename match), `apps/forms/validator.py` (FILE = existence
only), `apps/forms/engine.py`/`dynamic.py` (FILE resolves `resume_path`
but Lever hidden inputs never reach the filler), `apps/forms/scanner.py`
(`BULK_EXTRACT_JS` dropped `accept`; `FormField.metadata` had no accept),
`apps/forms/resolver.py` (FILE → `resume_path` if `is_file`), 
`apps/applications/readiness.py` (per-job ledger, no hash binding),
`apps/applications/worker.py` (idempotent, unverified→unknown),
`apps/discovery/queue.py` (`claim_specific`/`release` owner-guarded),
`config/profile.json` + `config/resume.pdf` (128,395 bytes, real PII —
NOT transmitted; no upload approval exists).

Changed:
- `apps/forms/upload_status.py` (new): `FILE_SELECTED` / `UPLOAD_PENDING` /
  `UPLOAD_CONFIRMED` / `UPLOAD_REJECTED` / `UPLOAD_UNVERIFIED` /
  `UPLOAD_CONTROL_UNSUPPORTED`, `parse_accept`, `extension_allowed`,
  `check_document` (exists/readable/extension/size), 
  `collect_upload_evidence` (el.files names-only + Lever
  `.resume-upload-filename/-success/-failure/-working` probes, form- then
  page-scoped), `classify_upload`.
- `apps/forms/executor.py` `_file`: input[type=file] guard → accept-aware
  `check_document` → `set_input_files` → 3 s confirmation poll; returns
  classification in reason; `UPLOAD_REJECTED` on failure badge; no blind
  retries. Reuses the single upload path (no second implementation).
- `apps/forms/scanner.py`: `BULK_EXTRACT_JS` emits `accept`; 
  `FormField.metadata["accept"]` preserved.
- `apps/forms/verifier.py` FILE: basename match when expected is a path.
- `apps/forms/validator.py` FILE: readability + extension whitelist
  (pdf/doc/docx/txt/rtf) + non-empty + 10 MB ceiling.
- `tests/test_upload_validation.py` (new, 20 tests, fixtures only).

## B. Selected Lever job and URL validity

Job 1371 (Palantir, Backend SWE Application Development),
`https://jobs.lever.co/palantir/ab7e3425-81d5-4705-a7b5-cd60c8a45cdb/apply`
— the already-explored job; URL still valid. `final_url` identical after
navigation (3.5–4.2 s), hostname `jobs.lever.co`, 60 fields,
`scan_scope=dialog_fallback`. Claim → explore → release cycle used
(`claim_specific` + owner-guarded `release`).

## C. Document used (synthetic, no applicant data)

No operator approval exists to transmit `config/resume.pdf` (real PII),
so NO real resume was used. Attempt 1: 78-byte synthetic PDF →
transport attached but Lever parser reported "Couldn't auto-read resume"
(`UPLOAD_PENDING`, working spinner). Attempt 2: 825-byte synthetic PDF
with extractable text ("Synthetic Test Applicant", no PII) → transport
confirmed (below). Real resume bytes never left the machine; upload
artifacts contain filenames only (PII grep: 0 hits).

## D. Upload control and interaction

Inventory: exactly one `input[type=file]`, `id=resume-upload-input`,
`name=resume`, visible+enabled, `accept=null` (Lever advertises no accept
list → default whitelist applied). Scanner snapshot omits it (hidden-input
pattern); the dry-run drives the inventoried node directly via the shared
`FormExecutor._file` (same production path, hidden-capable since
`set_input_files` works on hidden inputs). Sequence: claim → goto →
scan → inventory → `check_document` → `set_input_files` → 3 s
confirmation poll → screenshots/DOM → readiness → release. Final Submit
never clicked; no account/draft created.

## E. Evidence supporting the upload result

Attempt 2: `el.files=[{name: synthetic_resume2.pdf}]`,
`success_visible=true`, `failure_text=""` (scoped),
`working_visible=false` → **`UPLOAD_CONFIRMED`** (transport),
`upload_reason="UPLOAD_CONFIRMED: uploaded: 1 file(s)"`, 1732 ms.
Page-scope probe also sees 1 `.resume-upload-success` node. Caveat: a
page-scope `.resume-upload-failure` node with "Couldn't auto-read resume"
remains (Lever resume auto-parse could not extract fields from synthetic
content; `filename_displayed=""`, 0 filename nodes). So: file transport
CONFIRMED, resume auto-parse LIMITED by synthetic content — a real,
well-formatted resume is needed for full parse confirmation. Attempt 1
(78-byte) is the negative control: `UPLOAD_PENDING` + parse failure,
proving the pipeline distinguishes transport from parse. Per policy this
is reported as transport-confirmed with a parse limitation, not as a
fully parsed application-ready upload.

## F. Server-side / UI limitations

- Lever exposes no `accept` attr (default whitelist used); no size error
  observed (825 B ≪ limit).
- Upload is async (working spinner → success badge); the old code returned
  on `el.files` alone and would have missed this. Fixed with poll loop.
- Auto-read parse fails on synthetic content (expected); filename display
  absent in headless DOM dump (`final.html` truncated pre-upload-section,
  live locators authoritative).
- Scanner snapshot excludes the hidden resume input (inventory covers it);
  full fix (scanner-visible hidden file inputs with accept metadata) is
  future work — dry-run uses inventory + shared executor, no fork.

## G. Form-validation result

`FormValidator.readiness_report` on the live snapshot: 49 required
detected (language multi-selects inflate the count), 0 answered in this
upload-only run (name/email/location/consent untouched by design),
`ready=false`. No validation errors, no unsupported required controls.
Upload presence does not make the form ready — correctly blocked pending
full fill + declared policies.

## H. Submission status — remains false

`submitted=false` in all artifacts; no submit click exists in the
exploration/dry-run path (`SUBMISSION_SKIPPED`, `FINAL_SUBMIT_RE` guard in
`exploration/reveal.py`); no ATS `apply()` exists. Nothing marked
SUBMITTED/SUCCESS.

## I. Queue and state verification

Pre: job 1371 QUEUED, `submission_unknown=false`. Claimed by
`worker-<host>-<rand>` (PREPARING), released owner-guarded to QUEUED.
Post (all runs): 1636 jobs total, **0 SUBMITTED, 0 submission_unknown,
0 PREPARING**; job 1371 QUEUED. Discovery code untouched; main profile
`data/browser_profile` used; ATS discovery browserless (unchanged);
no attempt counters incremented; UNKNOWN protections preserved
(worker `mark_unknown` on unverified success; queue excludes unknown from
claims; no blind reset).

## J. Tests run and exact results

- New `tests/test_upload_validation.py`: **20 passed** (exists/missing/
  unreadable/extension/accept-parse/size/control-select/unsupported/
  retryable-clean-fail/FILE_SELECTED-vs-CONFIRMED/confirmed/rejected/
  classify/basename-verify/no-submit/duplicate+unknown+docs-block/
  worker-unknown/release-owner/profile-schema/legal-blocked).
- Regression: `tests/test_application_hardening.py` +
  `tests/test_application_exploration.py`: **45 passed**.
- Live: 2 controlled Lever 1371 dry-runs (synthetic; PENDING→parse-fail,
  then CONFIRMED-transport + parse-limitation), artifacts under
  `data/application_upload_dryrun/<stamp>/lever/job_1371/`.

## K. Applicant-profile fields requiring operator input

Schema is flat + `application_preferences` + `consent_policies` +
`default_answers`; do NOT invent fields. Exact shapes:
- `portfolio` (string URL, currently `""`): set e.g.
  `"https://…"` or leave `""` → portfolio questions stay unresolved
  (correct, tested).
- `referral_source` (string, currently `""`) + 
  `application_preferences.job_source` (currently `"LinkedIn"`):
  referral questions answer `job_source` only if the form offers that
  option (validated downstream); set `referral_source` to an exact
  offered label or leave `""`.
- `consent_policies` (object, currently `{}`): key = field `canonical`
  (e.g. `"yes_i_consent"`), value = `"yes"`/`"no"`/`true`/`false`.
  Unknown consent/AI-use/work-auth/non-compete stay unresolved until an
  entry exists — verified (resolver returns None; readiness blocks).
- `application_preferences.decline_demographic_questions` (bool,
  currently `false`): flip to `true` ONLY on applicant instruction to
  auto-answer optional EEO with decline options; required demographics
  without answers stay blocked.
- `resume_path` (currently `"config/resume.pdf"`, valid): operator must
  explicitly approve each live transmission; cover letter has NO key —
  add `"cover_letter_path": "<path>"` only if a file exists AND resolver/
  validator are extended to prefer it for cover-letter fields (currently
  they resolve `resume_path` for all FILE kinds — gap noted).
- `personal_information.{gender,pronouns,ethnicity,race,religion,
  veteran_status,disability_status}` (all `null`): do NOT infer; leave
  null unless applicant declares.
- `legal.non_compete` (`null`), `security_clearance` (`null`):
  leave null → non-compete/AI questions stay held for review.

## L. Approval-gated workflow design (NOT implemented)

No global submit switch. New `ProviderApplicationService` reusing
worker/queue/state-machine/idempotency/readiness/answer-cache:

```
prepare(job_id, applicant_id) → PreparedApplication{prepared_id, job_id,
  applicant_id, state_hash, answers{question→answer+source+confidence},
  documents{name+sha256+upload_status}, readiness, review_text}
review(prepared_id) → render_review() bundle (operator reads)
approve(prepared_id, approver) → ledger{prepared_id, job_id,
  applicant_id, state_hash, approver, at}  // one job, hash-bound
submit(prepared_id) → outcome  // only path that clicks Submit
```

`submit()` preconditions (any fail → block, no click): approval exists
for THIS prepared_id AND state_hash matches current prepared state
(anti-reuse on changed answers/docs); `applicant_id` matches expected;
idempotency clear (`already_submitted`/`submission_unknown` block);
claim owned by this worker; URL matches job; `readiness_gate.ready`;
all required documents `UPLOAD_CONFIRMED`; declarations unheld or
explicitly policy-approved. Then: attach docs → fill → verify →
re-gate → single guarded submit click → confirmation check (URL change /
success text / confirmation id) → `mark_submitted` ONLY on verified
confirmation; ANY ambiguity → `mark_unknown` + 
`UNKNOWN_SUBMISSION_STATE` (never reset blindly, never resubmit).
Duplicate `submit()` on same prepared_id is idempotent (ledger +
idempotency short-circuit).

State transitions:
`QUEUED --claim--> PREPARING --prepare--> PREPARED --approve-->
APPROVED --submit--> SUBMITTING --verified--> SUBMITTED`
(`SUBMITTING --ambiguous--> UNKNOWN_SUBMISSION_STATE`,
`SUBMITTING --retryable--> FAILED --release--> QUEUED`,
challenge/auth → REQUIRES_HUMAN). Non-submit paths always release to the
valid pre-application state (QUEUED).

Failure handling: wrong-field/extension/size/unreadable → block at
`prepare` with reason; transport fail → FAILED (operator decides retry,
no auto-loop); UI-confirmation missing → UPLOAD_UNVERIFIED → block;
server reject → UPLOAD_REJECTED → block + sanitized diagnostics (URL,
host, field id/label, input type, accept, filename, timing, validation,
screenshot, focused DOM, classified reason; never file bytes/cookies/
tokens/bodies); navigation mid-submit → UNKNOWN (no resubmit).

Tests (fixtures, no live CI): extend `test_upload_validation.py` +
`test_application_hardening.py` with prepare-hash-mismatch blocks,
cross-job approval reuse rejected, `approve("all")` rejected, stale-state
submit blocked, double-submit idempotent, unverified-confirm → UNKNOWN,
unknown never auto-reclaimed by `recover_expired_claims`.

Affected files: new `apps/applications/submission_service.py`
(prepare/review/approve/submit); `apps/applications/readiness.py`
(+ state_hash binding); `apps/applications/providers/base.py`
(`apply(job, prepared)` signature); per-provider `apply()` later
(`lever.py`/`greenhouse.py`/`ashby.py` new); `apps/pacing/*` untouched
semantics; `data/review_approvals.jsonl` → v2 records with hash.

## M. Remaining blockers and next implementation step

1. Real-resume transmission needs explicit per-destination operator
   approval (still absent → live parse confirmation pending).
2. Cover-letter path has no schema key/resolver branch.
3. Hidden file inputs invisible to scanner snapshot (inventory workaround).
4. Combobox scan-time options empty; review-button page-scoped.
5. No ATS `apply()` exists — pilot submission impossible by design.
Next: applicant decides K (portfolio/consent/decline/cover-letter +
upload approval), then implement `submission_service.py` per L behind the
existing readiness gate + hash-bound ledger, with fixture tests above —
still no unattended submit.
