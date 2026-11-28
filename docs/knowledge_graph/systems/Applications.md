---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Applications

The application lifecycle: deciding that a job can be applied to,
filling its form, verifying what happened, and never submitting without
approval.

## Modules

| Module | Role |
| --- | --- |
| `apps/applications/application.py` | `DeterministicApplicationAgent` — the workflow controller |
| `apps/applications/application_method.py` | Classifies the apply path before committing to it |
| `apps/applications/easy_apply.py` | LinkedIn Easy Apply dialog interaction + submission confirmation |
| `apps/applications/form.py` | Legacy LinkedIn form filling (`fill_form_page`, `upload_resume`) |
| `apps/applications/form_resolver.py` | Legacy deterministic answer resolution |
| `apps/applications/form_parser.py` | HTML form field extraction (`extract_form_fields`) |
| `apps/applications/form_validator.py` | Legacy answer validation |
| `apps/applications/readiness.py` | The readiness gate and the per-job approval ledger |
| `apps/applications/worker.py` | `ApplicationWorker` — queue-driven, approval-gated application |
| `apps/applications/services.py` | HITL question/answer service + `ResumeCheckpoint` |
| `apps/applications/harvest.py` | Read-only harvesting of unresolved questions |
| `apps/applications/normalizer.py` | **Empty module** — see [[docs/knowledge_graph/KNOWN_ISSUES]] #K9 |
| `apps/applications/sqlite_logger.py` | `SQLiteAppliedJobsLogger` — the `applied_jobs_tracking` table |
| `apps/applications/timing.py` | Per-stage duration telemetry (never answers or page content) |
| `apps/applications/models.py` | `Application`, `ApplicationQuestion`, `UserQuestion` |
| `apps/applications/providers/base.py` | `ApplicationProvider` protocol, `ApplicationOutcome`, `ApplicationUnknownOutcome` |
| `apps/applications/providers/fake.py` | Deterministic provider for tests and dry runs |
| `apps/applications/patterns/` | Learned form/workflow patterns and their matcher |
| `apps/applications/intelligence/` | Workflow observation, adaptive hints, form fingerprints |
| `apps/applications/exploration/` | Read-only form exploration and artifact collection |
| `apps/forms/` | The form engine: scanner, resolver, executor, validator, verifier |
| `apps/external_applications/` | Durable queue for non-LinkedIn applications + the Google Forms worker |

## The apply-method decision comes first

`apps/applications/application_method.py` classifies the page **before**
the agent commits to a workflow:

| Verdict | Meaning |
| --- | --- |
| `EASY_APPLY` | LinkedIn's native Easy Apply control is present |
| `EXTERNAL_APPLY` | "Apply on company website" style link |
| `NO_APPLY_BUTTON` | The detail page loaded but there is no apply control |
| `JOB_UNAVAILABLE` | Closed / removed / no longer accepting |
| `AUTH_REQUIRED` | Redirected to a login page |
| `CHECKPOINT` | A security challenge |

Detection priority: security/auth state → job unavailable → easy apply →
external apply.

## The form engine

`apps/forms/engine.py:FormEngine` is the public facade. `process(page)`
runs:

```
scan  →  resolve  →  validate  →  execute  →  rescan
```

| Stage | Module | Contract |
| --- | --- | --- |
| Scan | `apps/forms/scanner.py:FormScanner` | One browser round trip returns the metadata for all controls. Frame-hosted forms are supported; challenge/CAPTCHA frames are excluded by URL classification and can never be scanned |
| Resolve | `apps/forms/resolver.py:FormResolver` | Deterministic resolution only — **never invents an answer**. `is_generative_question(field)` marks the fields that may fall back to the LLM |
| Execute | `apps/forms/executor.py:FormExecutor` | Writes to the **live** DOM. `fill(...)` returns `(success, reason)`; success is never claimed merely because Playwright did not raise |
| Validate | `apps/forms/validator.py:FormValidator` | Validates a resolved answer against the current `FormField` model. The validator does not assume a field containing "phone" is a phone field |
| Verify | `apps/forms/verifier.py:FormVerifier` | Re-reads the **live** browser state. It never relies on `FormField.value`, which is a pre-execution snapshot |

`apps/forms/dynamic.py:DynamicFormRunner` owns the loop, including the
LLM fallback, the answer cache and the pending-questions file.

Specialised resolvers:

- `apps/forms/country_resolver.py` — deterministic country and
  country-code selectors.
- `apps/forms/phone.py` — groups related phone fields.
- `apps/forms/classifier.py` — explicit question classification.
  Conservative: only high-confidence classifications enable the
  deterministic paths; low confidence falls back to the LLM.
- `apps/forms/upload_status.py` — distinguishes a file input returning
  from an upload actually being confirmed.

## Learned patterns

`apps/applications/patterns/` stores learned form and workflow patterns
with a confidence score, success rate and health:

- `FormPattern` — `promote` / `demote` / `record_success` /
  `record_failure` / `record_drift`.
- `PatternMatcher` — exact, company-scoped, global and partial matching
  with a similarity breakdown.
- `PatternLearningAdapter` — records observations, extracts field
  concepts and workflow shapes, prunes old observations and evicts stale
  patterns.

`apps/applications/intelligence/` consumes them:

- `ApplicationIntelligence` — observes each workflow transition
  (`on_job_opened`, `on_easy_apply_detected`, `on_form_detected`,
  `on_review`, `on_submit_ready`, `on_confirmed`, `on_needs_review`, …).
- `ApplicationWorkflowHistory` — the state path of one run.
- `compute_form_fingerprint` — a structural fingerprint used to detect
  form drift.
- `build_scanner_hints` / `build_resolver_hints` / `build_workflow_hints`
  — the adaptive hints fed back into the form engine.

## Approval and submission

Two independent gates, described in full in [[docs/knowledge_graph/SAFETY_AND_POLICIES]]:

1. **Readiness gate** — `apps/applications/readiness.py:readiness_gate`.
   Any unknown blocks.
2. **Per-job approval** — `data/review_approvals.jsonl`, via
   `approve()` / `is_approved()`. One job id only. **Optional since
   2026-11-29** (`applications.require_per_job_approval`, default false).

`apps/applications/worker.py:ApplicationWorker` enforces the approval
(when configured) before any provider work and refuses to resubmit a job
whose submission state is unknown.

`apps/applications/management/commands/application_submit.py` adds two
more requirements on top: `--submit` and `JOBAGENT_ALLOW_SUBMIT=1`.

## Submission verification

`apps/applications/easy_apply.py`:

- `find_submit_button_with_evidence(page)` returns the control **and**
  the evidence that it is a genuine final-submission control (navigation
  buttons such as *Next* or *Save* never score positively).
- `_wait_for_submission_confirmation(page, timeout_ms)` polls for a real
  confirmation.
- `_collect_confirmation_evidence(page)` returns structured identifiers,
  never raw text.
- `_confirmation_result_from_evidence(evidence)` maps them to
  `CONFIRMED` / `NEEDS_REVIEW` / `FAILED`.

A click alone is never success.

## State vocabulary

`apps/applications/intelligence/workflow_state.py:ApplicationWorkflowState`
is the in-run vocabulary. `TERMINAL_STATES`, `SUCCESS_STATES`,
`REVIEW_REQUIRED_STATES`, `FAILURE_STATES` and `SKIP_STATES` are
exported for classification.

The queue vocabulary is `apps/pacing/state_machine.py:ApplicationState`
— see [[docs/knowledge_graph/DATA_MODEL]] and [[docs/knowledge_graph/systems/Pacing-and-Retries]].

## External applications

`apps/external_applications/` handles applications that are not
LinkedIn:

- `detector.detect_application_provider(url)` — the single place that
  knows provider hostnames.
- `queue.py` — a durable queue keyed by the normalised URL.
- `google_forms/` — `extractor` (one browser round trip),
  `resolver` (reuses the existing `FormResolver`), `submitter`
  (fill, validate, submit, verify) and `worker` (the pool).

The LinkedIn workflow never waits on this worker.

## Related

- [[docs/knowledge_graph/EXECUTION_FLOWS]] Flows 3, 4, 5 and 6.
- [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S1–#S8.
- [[docs/knowledge_graph/systems/Knowledge-and-Answers]] — where the answers come from.
- [[docs/knowledge_graph/FAILURE_MODES]] — the form and submission failure tables.

## Per-job resume (ADR-0009)

`DeterministicApplicationAgent._prepare_resume(job)` runs once after the
job page opens: JD text from `JobCard.job_description` or the page →
`latex_tailor.tailor_resume_for_job` (fit gate, reorder-only tailoring of
`data/resume.tex`, verification, pdflatex) → `FormResolver.resume_override`.
Any failure falls back to the compiled master, then to profile
`resume_path`. Decisions are logged to `data/tailored_resumes/index.jsonl`;
`python manage.py tailor_resume --discovered-job <id> --show-diff`
reproduces one decision.

## Selective application (2026-11-28)

LinkedIn Easy Apply now decides before typing:

1. **Fit gate** — in `_handle_job_details`, after the auth / security /
   unavailable checks and before Easy Apply is clicked:
   `_prepare_resume` → `_selection_decision` → `job_policy.evaluate`
   (`apps/applications/job_policy.py`, settings `job_selection` in
   `config/automation.yaml`, 2026-11-29). Skip codes, in order:
   `SELECT_TITLE_LEVEL` (senior/staff/lead/principal/architect/manager/
   head/director/VP/chief; "Member of Technical Staff" is kept),
   `SELECT_ROLE_FAMILY` (off-target or non-engineering title),
   `SELECT_BAD_TERMS` (unpaid, commission-only, pay-to-apply; negated
   mentions and "unpaid leave" ignored), `SELECT_GEOGRAPHY` (abroad:
   kept only when remote and stated open to India/APAC/worldwide, or in a
   sponsor country with sponsorship offered; "Remote (KE)" is in-country),
   `SELECT_LANGUAGE` (required non-spoken language, or non-English JD),
   `SELECT_TOO_SENIOR` (asks > `max_years_required`), `SELECT_LOW_FIT`
   (`min_fit` 0.5, or `min_fit_junior` 0.4 when ≤ 2 or no years asked).
   No readable JD → `CODE=SELECT_NO_JD`. Fit compares against
   `experience.developer_years` (all development experience), falling
   back to `experience.total_years`. Toggles: `job_selection.enabled`,
   `resume_tailoring.select_jobs_by_fit`. Verified by
   `tests/test_job_policy.py` and a dry evaluation of 2,089 stored JDs;
   not yet live-run.
2. **Plan gate** — `_handle_form` Phase 1.5 `_plan_unanswerable`: every
   required empty field is resolved offline first. Any unanswerable →
   nothing is typed, all of them go to HITL in one batch, the dialog is
   discarded (`_discard_application`), `CODE=PLAN_BLOCKED`.
   On LinkedIn, `_treat_as_required` also counts every unmarked radio /
   select / combobox as required unless its label says optional: the
   current markup does not mark required choices (Staffington,
   2026-11-28: unmarked commute radio → Review stalled). LinkedIn only
   shows step N+1 after step N's required answers are in, so the gate
   runs per step; a block on a later step discards the whole draft.
3. **Error gate** — `_inline_form_errors` before Next, before Review,
   after an unverified transition and when Review does not reach the
   submit state (`_validation_stop`); any visible validation message →
   `CODE=FORM_VALIDATION_ERROR`, dialog discarded. `role=alert` text
   counts only when it looks like an error (`_looks_like_error`), because
   LinkedIn's success toast "Resume uploaded successfully" uses it too.
4. **Resume upload** — Phase 1.2 `_ensure_resume_uploaded`: on the step
   that lists earlier resumes as radios, click "Upload resume", feed the
   compiled PDF to the file chooser and wait until the radio for that
   filename is checked; otherwise `CODE=RESUME_UPLOAD_FAILED`, dialog
   discarded. Verified live 2026-11-28 (runs 4 and 6).

Live LinkedIn markup (2026-11-28): the modal is `<dialog open
data-testid="dialog">`; search results are
`div[role=button][componentkey^=job-card-component-ref-<id>]`; the JD is
`span[data-testid=expandable-text-box]`. The intelligence layer scans an
iframe only when the main document has no open dialog (LinkedIn pages
carry unrelated iframes).

Years answers are floored whole numbers unless the question asks for a
decimal, and a years question that names a technology with no recorded
years (`skills.experience_years`) is not answered from another skill or
the total — it goes to the plan gate.

Resume: `config/resume.pdf` was removed; every upload is compiled from
`data/resume.tex` (tailored, or the compiled master;
`FormResolver` falls back to `latex_tailor.compiled_master()`).

## Archiving old held applications (2026-11-29)

`manage.py archive_old_applications` writes
`data/learning/archive-<stamp>.json`. The report covers why held jobs
stopped, and each distinct held HITL question with whether today's
rules answer it from facts. Values are never written to the report.

With `--apply` it does three things:
- backs up `data/jobagent.db`;
- moves `needs_review` / `ready_to_submit` / `processing` tracking rows
  to `archived` (old status kept in the note; still "seen");
- expires pending HITL questions.

`unknown` and `confirmation_wait` are never touched. It was run on
2026-11-29: 819 jobs archived and 199 questions expired. At that point
the rules answered 62 of the 145 distinct questions, after the operator's
language facts were added.
