---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Known issues and discrepancies

Findings recorded while building this graph. Each item states what was
checked, what was found, and how confident we are.

Items are ordered by how likely they are to mislead a future agent.

---

## K1 — `auto_submit` defaults to **true** in the Django configuration

**Confidence:** high — `verified_from_source`

`README.md` says:

> Keep `"auto_submit": false` until you have inspected the agent's
> behavior. `--auto-submit` or `"auto_submit": true` enables final
> submissions.

`COMMANDS.md` similarly presents `--auto-submit` as the opt-in.

But the Django-backed configuration model defaults it to **on**:

- `apps/configs/models.py:91` — `auto_submit = models.BooleanField(default=True)`
  on `JobAgentConfig`
- `apps/configs/models.py:213` — same default on `AgentRun`
- `apps/configs/services.py:336` — `config.auto_submit = data.get("auto_submit", True)`
- `apps/configs/migrations/0001_initial.py:28,84` — the default is baked
  into the schema

`apps/configs/runtime.py:90` reads that value straight into the runtime
dictionary, and `main.py:_resolve_auto_submit` (`main.py:536`) treats a
truthy `search_config["auto_submit"]` as permission to submit.

**Consequence:** on a fresh database the configuration says auto-submit is
enabled, even though the CLI flag defaults to off. The CLI flag is not the
only gate.

**Not changed here.** Fixing the default is a behavioural change to a
safety-relevant switch and needs an explicit decision (see
[[docs/knowledge_graph/decisions/ADR-0004]]). Until then, treat "auto-submit is off" as
*unverified* for any path that reads the Django configuration, and check
the actual value at runtime.

---

## K2 — `apps.llm.LLMRouter` is documented as the LLM interface but nothing imports it

**Confidence:** high — `verified_from_source`

`README.md` states:

> **LLM interface: `apps.llm.LLMRouter`** (small-model-first, Ollama
> transport, `OLLAMA_URL` env). Defaults: `qwen3.5:9b` fast path,
> `gpt-oss:20b` strong path.

In the current tree, `apps/llm/llm_router.py` has **no first-party
importer** — no module, script or test imports `LLMRouter`,
`SemanticDecision` or `apps.llm.llm_router`.

What the code actually uses for LLM work:

| Provider | Module | Used by |
| --- | --- | --- |
| Mistral | `apps/llm/mistral.py` | `main.py:2574`, `apps/wellfound_dom/llm_policy.py`, `scripts/wellfound_dom_run.py`, `scripts/wellfound_live_dryrun.py` |
| OpenRouter | `apps/llm/openrouter.py` | `scripts/wellfound_live_dryrun.py`, `apps/wellfound_dom/llm_policy.py` |
| OpenCode CLI | `apps/llm/opencode_provider.py` | `scripts/wellfound_live_dryrun.py`, `apps/wellfound_dom/llm_policy.py` |
| Ollama (local) | `apps/knowledge/resolution/ollama_v2.py`, `apps/knowledge/resolution/ollama.py` | The knowledge/form resolution path |

**Consequence:** the README's LLM architecture paragraph does not describe
the current code. `LLMRouter` looks like a leftover from an earlier
design. Either the README needs updating or `LLMRouter` needs to be
wired in — but not both.

---

## K3 — `apps/core/constants.py` defines an application status enum that nothing uses

**Confidence:** high — `verified_from_source`

`apps/core/constants.py` defines `ApplicationStatus` (26 states),
`ApplicationMethod` and `FailureCategory`, plus `validate_config()`.
Nothing in `apps/`, `main.py`, `supervisor.py`, `scripts/` or `tests/`
imports `apps.core.constants` or `ApplicationStatus`.

The states that *are* live live in two other places:

- `apps/pacing/state_machine.py:ApplicationState` — the queue vocabulary
  used by `apps.discovery.queue` and `apps.applications.worker`.
- `apps/applications/intelligence/workflow_state.py:ApplicationWorkflowState`
  — the in-run workflow vocabulary.

**Consequence:** three status vocabularies exist in the repository, one of
which is dead. Use `ApplicationState` for queue work and
`ApplicationWorkflowState` for in-run work; do not reach for
`ApplicationStatus`.

---

## K4 — `apps/observability/codes.py` duplicates `apps/observability/events.py`

**Confidence:** high — `verified_from_source`

`apps/observability/codes.py` defines the canonical `ErrorCode` enum with
the documented `CODE=<NAME>` aggregation convention. But every live
import takes `ErrorCode` from `apps.observability.events` instead:

- `apps/observability/health.py:7`
- `apps/observability/summary.py:8`
- `apps/observability/integration.py:10`
- `apps/observability/__init__.py:12`

**Consequence:** two `ErrorCode` enums exist. The duplication is
acknowledged in the source itself — `apps/observability/events.py:38-40`
says *"canonical names live in apps.observability.codes.ErrorCode;
duplicated here for backwards compatibility with existing imports"*. A
`CODE=` written from `codes.py` may still not compare equal to one
written from `events.py`, because the duplication is by value, not by
alias. Check which module a caller imports before comparing error codes.

---

## K5 — `apps/browser/browser.py` (`BrowserExecutor`) has no caller

**Confidence:** high — `verified_from_source`

`apps/browser/browser.py` implements a structured `BrowserAction`
executor with its own `ActionValidator` (`apps/browser/validator.py`),
security checks and an `auto_submit` guard. Nothing in the current tree
imports it: no board adapter, no application module, no script, no test.

**Consequence:** the "semantic DOM snapshot → structured BrowserAction
JSON" loop described at the top of `README.md` is not the loop the
current code runs. The live path is
`apps.applications.application.DeterministicApplicationAgent` driving
`apps.applications.easy_apply` and `apps.forms` directly.

---

## K6 — `config/automation.yaml` declares a `workday` policy with no provider

**Confidence:** high — `verified_from_source`

`config/automation.yaml` has a `workday:` provider policy
(`requestsPerMinute: 6`, `autonomousSubmissionAllowed: true`), but there
is no `apps/discovery/ats/workday.py` and no `@register_ats_provider("workday")`.
The registered providers are `greenhouse`, `lever`, `ashby` and `indeed`
(fail-closed).

**Consequence:** the policy is inert. `docs/source_registry.md` mentions
"future: workday" — treat it as future, not present.

---

## K7 — The `arbeitnow` seed source has no provider

**Confidence:** high — `verified_from_source`

`data/job_sources_seed.json` contains an `Arbeitnow (future global board)`
row with `provider: "arbeitnow"` and `enabled: false`.
`apps/discovery/models.py:191` documents that `source_type="job_board"`
exists for such future global boards. No `arbeitnow` provider is
registered.

**Consequence:** if that row is ever enabled, `select_sources()` will
skip it as "provider not in the provider registry" — which is the
correct, safe outcome. There is no partial implementation to clean up.

---

## K8 — Two discovery persistence pathways are not unified

**Confidence:** high — `verified_from_source`

Browser-board discovery writes to `applied_jobs_tracking` (a standalone
SQLite file, keyed by `job_id` + `identity_fingerprint`). Source-driven
ATS discovery writes to `discovered_jobs` (Django ORM, keyed by
`(provider, external_job_id)` with a canonical-URL fallback).

No code in the current tree reconciles the two. A posting reachable from
both a board and an ATS provider exists as two unrelated records with two
different identity rules.

**Consequence:** cross-pathway deduplication is an open design question,
not a feature. See [[docs/knowledge_graph/decisions/ADR-0002]].

---

## K9 — `apps/applications/normalizer.py` is an empty module

**Confidence:** high — `verified_from_source`

The file contains only `from __future__ import annotations` (36 bytes).
The normalisation that matters lives in `apps/discovery/identity.py`,
`apps/jobboards/search.py` and `apps/jobboards/remote_filter.py`.

**Consequence:** do not look there for job normalisation logic.

---

## K10 — `docs/testing.md`'s measured baseline is out of date

**Confidence:** high — `verified_by_test` (collection count)

`docs/testing.md` records "1575 tests passed, 1 warning, exit 0" measured
on 2026-10-17. At the time this graph was built (2026-10-20) pytest
collects **1683 tests**. The *profile structure* in `docs/testing.md` and
`pytest.ini` is still accurate and is the part to rely on; the number is
not.

---

## K11 — `docs/source_registry.md` describes an earlier provider set

**Confidence:** medium — `verified_from_source` for the facts, `unknown`
for the intent

`docs/source_registry.md` §3 lists `GreenhouseProvider`, `LeverProvider`
and `AshbyProvider`. The current registry also registers `indeed` — as a
deliberate fail-closed boundary that performs **no network calls** and
raises `ATSAuthorizationError`.

`docs/source_registry.md` is otherwise accurate about the two-registry
split, the selection rules, the health transitions and the rate limiting.

---

## K12 — `docs/linkedin_jobs_integration*.md` describe a code path that is present

**Confidence:** medium — `documented_not_recently_verified` for the
runtime claims

`docs/linkedin_jobs_integration.md` and
`docs/linkedin_jobs_integration_report.md` document `--discover-only`,
`--enrich`, `--allow-retry` and the `LinkedInProtectionError` behaviour.
The corresponding code exists (`main.py:run_discovery_only`,
`main.py:1540`; `apps/jobboards/search.py`) and the CLI guards match the
documented behaviour. The **live-run** claims inside the reports (exact
timestamps, observed DOM layouts, request counts) were not re-verified
while building this graph.

---

## K13 — `docs/indeed_integration*.md` are consistent with the code

**Confidence:** high for the guards — `verified_by_test`

The Indeed modules match their documentation: the ATS provider performs
no network calls and raises `ATSAuthorizationError`; the board adapter
is guarded by `JOBAGENT_INDEED_AUTHORIZED_BROWSER` for discovery and,
separately, `JOBAGENT_INDEED_AUTHORIZED_APPLY` for submission. Both
default to off. `main.py:_drop_blocked_boards` removes `indeed` from the
board list unless the browser switch is on, and an Indeed-only run exits
non-zero without launching a browser.

Note that `COMMANDS.md` and `README.md` describe Indeed only as
"disabled", while the module also implements an **operator-enabled,
human-supervised browser discovery route**. The distinction matters:
"disabled" is the default, not the only possible state.

---

## K14 — Several modules are only reachable through dynamic registration

**Confidence:** high — `verified_from_source`

These modules have no first-party importer but are definitely live:

| Module | Registered by |
| --- | --- |
| `apps/*/apps.py` | `jobagent_django/settings.py:INSTALLED_APPS` |
| `apps/*/management/commands/*.py` | Django's management command loader (by file name) |
| `apps/discovery/ats/*.py` | `@register_ats_provider(...)` + a side-effect import in `apps/discovery/sources/registry.py` |
| `apps/jobboards/boards/*.py` | `@register_board` |
| `apps/notifications/views.py` | `apps/notifications/urls.py` |
| `apps/knowledge/core.py` | `apps/knowledge/__init__.py` / `get_knowledge_core()` |

The generated graph records these as `registered_entry_point`, not as
import edges. See [[docs/knowledge_graph/generated/DEPENDENCIES]] for the raw import edges and
[[docs/knowledge_graph/ARCHITECTURE]] for the contracts.

---

## K15 — The `indeed` browser adapter's authorisation switches

**Confidence:** high — `verified_from_source`

`indeed_authorized_browser_enabled()` prefers the
`JOBAGENT_INDEED_AUTHORIZED_BROWSER` environment variable and falls back to
`settings.indeed_authorized_browser` (`apps/core/config.py`).
`indeed_authorized_apply_enabled()` follows the same pattern for
`JOBAGENT_INDEED_AUTHORIZED_APPLY` / `settings.indeed_authorized_apply`.
Both default to false.

**Consequence:** the two switches are configured identically. Turning
discovery on does **not** turn submission on — the apply guard requires
both switches, and this repository never sets the apply switch.

---

## K16 — Indeed browser discovery shares the fixed profile

**Confidence:** high — `verified_from_source`

All browser commands use the fixed `<repo>/data/browser_profile`, including
authorized Indeed discovery. Profile path overrides fail closed. See
[[docs/knowledge_graph/sources/Indeed]] and `docs/browser_profile.md`.

---

## K17 — Indeed serves a Cloudflare interstitial and HTTP 429 under repeated runs

**Confidence:** high — `verified_against_live_browser` (2026-10-19/20 and
2026-10-21)

Live runs showed both failure modes against the same dedicated profile:

- a Cloudflare "Just a moment..." interstitial (page title
  `Just a moment...`, ~250 characters of body text, zero result cards),
  and
- HTTP 429 responses, which the shared `SourceRateLimiter` turns into a
  persistent per-source backoff.

Both are now *classified and reported* rather than retried blindly:
`classify_indeed_session` returns `checkpoint` / `rate_limited`, the
source stops for the run, and `main` reports `blocked=checkpoint` /
`blocked=rate_limited` in the summary. The adapter also paces itself
between searches (`inter_job_delay_s`).

**The gap that was found on 2026-10-21 and is now fixed.** A challenge or
block page is *not* an HTTP 429: the site answers with HTTP 200 (the
interstitial) or HTTP 403 (the block), so `SourceRateLimiter.record_response`
never set a backoff for it — `backoff_until` stayed `0.0`, the next run
started immediately, and the refusal escalated from a challenge to a hard
block ("you have been blocked", Cloudflare ray id) within minutes. The
advice "wait for the backoff and re-run" was therefore unactionable: there
was no backoff to wait for.

Fixed by:

- `SourceRateLimiter.pause_source()` — persists a cooldown for a source
  that was *refused* (challenge/block), stored next to the request
  counters so it also applies to the next invocation. The stored
  `pause_reason` is shown in the refusal message.
- `record_response()` no longer clears a cooldown that is still running.
- `IndeedBoard` calls `pause_source()` when `classify_indeed_session`
  returns `checkpoint` / `access_denied` (30 minutes by default), so the
  next run refuses to start with `Source indeed is paused for …s after a
  site challenge or block.`
- Per-board pacing: the runtime configuration (`JobAgentConfig.
  board_overrides`, editable in Django Admin) may carry an `"indeed"`
  block (`keywords`, `inter_job_delay_s`, `max_pages_per_keyword`) that
  overrides the shared values. The defaults are conservative — one
  keyword, one page, a 20–40 s pause — because the shared values were
  doing 6 keywords × 5 pages = 30 search page loads per Indeed run.

**Consequence:** back-to-back Indeed runs on one profile will hit the
interstitial or a 429. Wait for the backoff (`source_rate_limits` in
`data/jobagent.db`) and re-run; do not add evasion. Stop on a challenge and
let the operator resolve it manually. There is no browser attach or bypass
mode (see [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S10).

**A second cause of the same symptom, found on 2026-10-21 and fixed.**
Every Indeed run reported `blocked=checkpoint` — including the 2026-10-19
run that discovered 8 jobs — and the real cause was never visible.
`CHALLENGE_MARKERS` matched the bare word `"captcha"`, and Indeed's
footer carries *"This site is protected by reCAPTCHA and the Google
Privacy Policy and Terms of Service apply."* on **every** page. Any page
without result cards was therefore classified as a checkpoint, including
a normally rendered, genuinely empty result set.

Fixed by matching only phrases a challenge *asks for* (`"i'm not a
robot"`, `"select all images"`, `"solve the captcha"`, …) and by
stripping the footer legal notice before matching. A rendered page is now
classified from what it shows. `classify_indeed_session` is a pure
function, so the regression is covered by unit tests.

**Measured on 2026-10-21, from the operator's browser, same profile and
same session:** a newly opened tab that navigated straight to the results
URL was served a challenge, while the operator's **existing** tab loaded
the results page with 17 result cards. This records a historical observation;
the former CDP attach path was removed when browser access was consolidated
through the fixed, verified profile.

---

## K18 — Resolved: profile tests avoid real browser sessions

**Status:** resolved 2026-11-19 — verified by test.

The former discovery/application storage-isolation test was removed with the
per-role profiles. Profile policy and manager launch behavior now use fake
Playwright contexts and do not access a real browser or network.

---

## K19 — The operator's approval ledger held 110 stale *test* approvals

**Confidence:** high — `verified_from_source` (file inspection)

**Status: remediated (2026-10-19), prevention in place.**

`data/review_approvals.jsonl` contained 110 entries, every one of them
`{"job_id": 1, "approver": "test", ...}`, written between 2026-10-17 and
2026-10-20 by the e2e test suite: `approve()` defaulted to the real
ledger path, so `tests/test_application_worker.py` and
`tests/test_application_dry_run.py` appended to the operator's file.

**Authorization effect (measured):** the ledger's `job_id` is the
Django `DiscoveredJob` primary key. The smallest `discovered_jobs.id`
in `data/jobagent.db` is **285**, so an approval for id 1 authorised no
existing job. It was a latent hazard, not an active authorization.

**Remediation (operator-approved):** the 110 `approver="test"` records
were pruned with `manage.py approval_ledger prune --approver-filter
test --apply`. The live ledger holds **0 records** and
`is_approved(1) == False`. Two byte-identical backups of the original
file remain: `data/backups/review_approvals.backup.20261019T194238Z.jsonl`
and `data/review_approvals.jsonl.backup.20261019T203628Z`
(sha256 `53a2ebf12d93d5968cdcb6a25d19e9d151f42ba85499930aa90847dc7d6582b4`).
No operator approval was removed — every record was a test artifact.

**Prevention (code, not convention):**

| Change | Where |
| --- | --- |
| The default ledger is resolved at call time (`resolve_ledger()`) instead of being captured as a function default argument | `apps/applications/readiness.py` |
| The ledger path is absolute and repository-rooted | `apps/applications/readiness.py:APPROVAL_LEDGER` |
| `revoke()` cancels an authorization without deleting the record (latest record for a job id wins) | `apps/applications/readiness.py` |
| An autouse fixture rebinds the default ledger to a temp file and hashes the operator's file before/after every test | `tests/conftest.py:_isolated_approval_ledger` |
| Operator-facing audit / revoke / prune command (`prune` needs `--apply` and backs up first) | `manage.py approval_ledger` |
| 13 regression tests | `tests/test_approval_ledger_isolation.py` |

**Verification:** the ledger's sha256 was unchanged (empty file) across
the complete `fast` + `contract` + `integration` + `e2e` test runs.

---

## K20 — Indeed's own application questions are not observed

**Confidence:** high — `verified_against_live_browser`

The read-only inspection of four Indeed listings (2026-10-19/20) shows
that the **listing page renders no application questions** — only the
site's own two search inputs. The question surface is behind the apply
control:

* "Apply now" (`directApply=true`) points at `smartapply.indeed.com`,
  a different origin from the listing page;
* "Apply on company site" (`directApply=false`) is a `<button>` with no
  `href`; the destination is resolved by Indeed's JavaScript and leaves
  Indeed entirely, so the questions live on the employer's ATS.

**Why it is not observed:** entering the apply route would be automated
Indeed Apply access, which the repository prohibits (S8b; Indeed's Terms
of Service require express written permission). The gap is recorded
explicitly as `question_coverage: "not_observed"` in
`apps/jobboards/boards/indeed_surface.py:provider_coverage()`.

**Consequence:** Indeed-discovered listings cannot be answered by the
agent as they stand. The external-ATS family is answerable in
principle — those questions are ordinary ATS questions the exploration
subsystem already harvests — but the exploration subsystem operates on
`discovered_jobs`, while the Indeed board deliberately writes to
`applied_jobs_tracking` (see #K8). Bridging the two is a separate,
explicit decision.

**Status:** open by design. See `docs/indeed_readiness_report.md` §5.


---

## K21 — Eligible lead count is bounded by the sources that report an employee count

**Confidence:** high — `verified_from_source`

`apps/leadgen` implements the full discovery, validation, dedup, scoring
and export pipeline, and it now runs against real records, but the number
of **eligible** contacts is bounded by two external facts:

1. which sources the operator is *authorized* to use, and
2. whether those sources report an employer size.

The sources in this installation:

* `operator_store` — imports the records the project already collected
  with the operator's own authorized session (the
  `linkedin_people_candidates` table). Real people, real titles, real
  profile URLs — but **no employee count**, so every contact is a
  candidate, not an eligible contact;
* `csv_import` / `linkedin_export` — **manual** sources: the operator
  imports an export they produced themselves
  (`manage.py import_contacts --source csv_import --file <export.csv>`);
* `web_discovery` — the permitted public-page adapter (a public search
  index and company-owned team pages). It needs no credential and no
  account. Its **search-index** channel is **blocked from this host**:
  the index answers with its own access-protection page
  (`html.duckduckgo.com`, HTTP **202**, failure category
  `access_protection`), even though its `robots.txt` allows every
  path. Under sustained use the answer escalates to HTTP **403** and
  then to connection timeouts. The refusal is retried with a bounded
  backoff and then reported as **blocked** with the hostname, the
  status and the category — it is never worked around. A *single*
  isolated query sometimes still succeeds (the probe returned 10
  results at 2026-10-21 23:47), which is why the refusal is treated
  as a throttle with a backoff and not as a closed door. Its
  **company-site** channel works and collects real records, but a
  company only yields contacts when its own site lists its people and
  publishes their profile links, so the yield per company is low;
* `index_duckduckgo_html`, `index_duckduckgo_lite`, `index_mwmbl`,
  `index_searxng` — the permitted public search indexes, each an
  **independent** adapter with its own capability check. The two
  DuckDuckGo endpoints are blocked from this host (as above);
  `index_mwmbl` is reachable but its index is small and it does not
  understand the `site:` operator, so it yields almost no profile URLs
  (the source-yield report states that);
* `wikipedia_directory` — the **employer** directory: the public
  category listings of the encyclopedia (robots-permitted) and the
  public item pages that state the employee count, the official
  website and the country. It produces employers, never people, and it
  is the source that gives the company-site channel its worldwide,
  industry-wide company list;
* `licensed_api` — a generic adapter for another provider with a
  documented people-search API. It ships **disabled** and without an
  endpoint.

There is deliberately **no** adapter that fetches a LinkedIn profile
page or that automates a LinkedIn search — see
[[docs/knowledge_graph/systems/Lead-Discovery]] and
[[docs/knowledge_graph/SAFETY_AND_POLICIES]].

**Consequence:** `manage.py show_discovery_report` reports the real
counts. The contacts are stored, with provenance, validation verdicts
and review items; they are not discarded. The sample list in
`docs/leadgen/sample_contacts.csv` exists to exercise the pipeline; it
is synthetic documentation data and is not part of the database.

**Status:** open by design. The remaining action is an operator action,
and it has two parts:

1. run the company-site channel over the employers the directory
   resolved (`manage.py import_contacts --source wikipedia_directory
   --stages companies --categories "Category:Software companies by
   country"`, then `manage.py import_contacts --source web_discovery
   --stages people --from-database --require-size`) and then
   `manage.py import_contacts --source web_discovery --stages
   company_enrich`, which fills the missing employee counts from a
   permitted public source and makes the eligible count real;
2. if the operator's network can reach a public search index that
   permits automated collection, use the search-index channel
   (`index: duckduckgo_html` / `searxng`); otherwise use the
   operator-assisted workflow (`index: operator_html`, saved result
   pages) — the code refuses to work around an index that refuses
   automated access.

The 2 000-10 000 target is **not** reached with the sources available
in this installation, and the report says so.

---

## K22 — Question coverage and the remaining answer gaps

**Confidence:** high — `verified_by_test` (offline replay, not a live run)

Replay of all 282 recorded HITL rows through `DynamicFormRunner`
(text controls, real facts, values never printed) on 2026-11-28:
pending questions answered went from **14/193** before ADR-0008 to the
figure in the change report; 89/89 previously answered still resolve.
Remaining gaps are **missing facts**, not matching:

- `compensation.current_ctc` and `compensation.expected_ctc` are stored
  as `0.0` while `experience.currently_employed` is true — almost
  certainly placeholders. The intent layer refuses them; before
  ADR-0008 the alias layer typed "0.0" into real CTC fields.
- No German/French/Dutch/Japanese/Tamil level facts
  (`language.<lang>.level`); `german_deu` etc. hold unexplained
  three-letter values and are not used.
- No `experience.years.<skill>` for Java, PHP, Ruby, .NET, domains
  (banking, semiconductor…) — answered once via HITL, then learned.
- No self-ratings (`skill_rating.<skill>.scale_10`).
- `skill.*=false` facts with context `cv_skills_absence` are inferred
  from the CV, not confirmed, so they are deliberately **not** used to
  answer "0 years".

## K23 — Answered HITL questions are never resumed

**Confidence:** high — `verified_from_source`

`handle_user_answer`, `webhook.py` and `telegram_poll.py` set
`ready_to_resume`, but nothing selects applications in that state
(0 rows in the DB on 2026-11-28). The answer is now learned
(ADR-0008), so the next run of the same job answers it, but there is no
automatic resume worker. LinkedIn also maps both `needs_review` and
`ready_to_submit` to `waiting_for_user` without storing the reason
(`linkedin_board.py` `update_status`), so 612 of 804 waiting rows have
no recorded cause.

## K24 — Inline validation errors after Next (partly resolved 2026-11-28)

**Confidence:** medium — `inferred_from_static_analysis`

`DeterministicApplicationAgent._wait_transition` waits for a page change
but never reads `[aria-invalid="true"]` / LinkedIn inline errors, so a
rejected value ends as a transition timeout (67 jobs) or "Next/Review
not detected" (206). Numeric LinkedIn inputs are now detected as
`NUMBER` (ADR-0008). `_inline_form_errors` now reads visible messages
before Next and after an unverified transition and aborts with
`CODE=FORM_VALIDATION_ERROR`; it also runs before and after Review. Live
runs (2026-11-28) showed `role=alert` carries success toasts, now
filtered. The error selectors themselves have not yet caught a real
LinkedIn error live. There is still no automatic correct-and-retry.

## K25 — The legacy resume-tailoring pipeline fabricates claims

**Confidence:** high — `verified_by_test` (end-to-end run, 2026-11-28)

`ResumeTailor.tailor_with_intelligence` (`tailor.py` + `intelligence.py`
`BulletRewriter`) appended JD technologies to unrelated bullets
("Cross-platform mobile app (iOS/Android) using react, postgres"); its
`FactualValidator` passed them. It also listed industry tags (`fintech`,
`saas`) as skills and could not render the applicant's template (missing
Jinja placeholders). It is **not** on the application path; the
`generate_tailored_resume` / `regenerate_tailored_resume` commands now
print a warning. Supported path: ADR-0009 (`latex_tailor.py`,
`manage.py tailor_resume`). `tests/test_resume_integrity_hardening.py`
still passes because it does not exercise the rewriter's appending.

## K26 — The uploaded resume was stale; tailoring has known limits

**Confidence:** high — `verified_from_source`

- `config/resume.pdf` (14 Aug) contained 9 of the 19 active bullets of
  `data/resume.tex` (5 Nov). It was **removed** (operator decision); every
  upload is compiled from `data/resume.tex`. `config/profile.json`,
  `config/facts.json` and the dashboard fact `contact.resume_path` still
  name the old path; the resolver falls back to the compiled master.
- Verified-skill additions (`skills.experience_years`, years > 0) are
  added only when the JD asks for them and the page still fits; on the
  operator's one-page resume Node.js never fits the Frontend & Backend
  row and is dropped for length.
- `marvosym` is not installed in this TeX Live and is loaded but unused
  by the master; builds write a stub `.sty` into the temp build dir.
- The fit score is a heuristic shortlist proxy, not a prediction; it is
  used only to decide whether to tailor, not whether to apply.
- LinkedIn preselects a previously uploaded resume; the agent now
  uploads and selects the compiled PDF explicitly (verified live). Each
  upload adds to the LinkedIn resume library (same filename appears to
  replace the earlier copy: the list stayed at 3 across runs).
- Skills named in the job title ("Software Engineer - RUST") count as
  required; missing one halves the fit.
- A dry run records the job as seen (`needs_review`), so later runs
  with `only_unseen_jobs` skip it.
- Wellfound (`apps/jobboards/boards/wellfound.py`) still uploads the
  profile `resume_path`; it was not changed while that file had
  uncommitted operator edits.

## Company intelligence (YC/Work at a Startup) — known limitations

* **Waas capture is signed-in evidence.** All four captures in
  `ycombinator/` are from a signed-in session; anonymous access to the
  directory/company/job pages is unverified. Live discovery requires a
  one-time Waas sign-in in the configured shared browser profile; the
  adapter raises `SourceAccessBlocked` (detection only) otherwise.
* **Directory pagination is unverified.** The saved directory page has no
  pagination links (React state + server-rendered cards).
  `WorkAtAStartupAdapter.list_directory` returns `incomplete=True` and
  never invents pages; coverage may be truncated by the source view.
* **Waas jobs carry no external ATS route.** `applyUrl` points at
  `account.ycombinator.com/authenticate`; whether Waas-hosted
  applications exist or redirect to an external ATS is unverified. Waas
  jobs are discovery/matching only until the route is verified; any
  application goes through the existing readiness gate + per-job approval.
* **`is_hiring` is a badge, not proof.** ACTIVE_HIRING-style verdicts
  require a `visible` unexpired job (`CompanyJobOpportunity`), never the
  badge alone.
* **People discovery at YC companies is read-mostly.** Waas gives founder
  LinkedIn URLs directly (highest-quality signal); broader people
  discovery reuses the existing LinkedIn people workflow unchanged and
  must obey the same pacing/protection rules.
* **Qualification is heuristic** (batch age, reported team size,
  title-keyword role match). It routes companies to PRIORITY_A/B or
  review — it does not verify candidate-employer fit; that stays with the
  existing matching engine at queue time.
* **Geography gate is synonym-based** (`eligibleCountries`, ISO-2 with a
  small synonym table); it is not a geocoder.

## K27 — Mistral key returns HTTP 402 (2026-11-29)

**Status:** open · **Evidence:** `verified_by_runtime` (picker evaluation,
2026-11-29). The configured `MISTRAL_API_KEY` / `MISTRAL_MODEL`
(`ministral-8b-latest`) answered every chat call with HTTP 402 (payment
required). The key picker therefore fell back to Ollama. Under the
operator rule, a real run stops after the first application that needs
the AI layer, until the key or plan is fixed. Fix: add credit or a plan
to the Mistral account, or set a working key. Then re-run the picker
evaluation in the scratchpad.
