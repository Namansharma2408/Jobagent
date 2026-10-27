# Indeed Readiness Report

Date: 2026-10-20 (authored) / observations executed 2026-10-19 20:40–21:10 UTC
Author: JobAgent engineering session
Scope: what the Indeed integration is *ready* for, what was observed, and
what is deliberately not done.

**Evidence labels** (same as `docs/indeed_browser_run_report.md`):

| Label | Meaning |
| --- | --- |
| `LIVE-BROWSER` | Observed in a real, visible Chrome session driven by Playwright |
| `SAVED-FIXTURE` | Verified against a committed, sanitized fixture |
| `REAL-DB` | Verified against `data/jobagent.db` with a SQL query |
| `MOCKED` | Verified with the fake Playwright harness (`tests/fakes.py`) |
| `NOT-TESTED` | Not exercised |
| `BLOCKED` | Could not be executed (with the concrete reason) |

**Nothing in this report enables submission.** The Indeed apply path stays
closed (`JOBAGENT_INDEED_AUTHORIZED_APPLY` unset), the discovery path never
calls `apply_to_job`, and the apply route was never entered.

---

## 1. Readiness summary

| Capability | State | Evidence |
| --- | --- | --- |
| Search → parse → persist (discovery) | **Ready** | `LIVE-BROWSER` run `disc-aac43e61b0`: 51 cards parsed, 30 remote-gate rejections, 21 accepted, 8 yielded, 8 duplicates, 0 errors; the run's card arithmetic reconciles exactly (§3) |
| Detail enrichment (`--enrich`) | **Ready** | `LIVE-BROWSER` run `disc-297aaeaa9c` (2026-10-19 19:14 UTC): 2 listings enriched, 4 174 + 6 331 chars of plain text |
| Route tracing (home → search → detail) | **Ready** | `LIVE-BROWSER`, §2 |
| Application-surface classification (native vs. external) | **Ready** | `LIVE-BROWSER` + `SAVED-FIXTURE`, §4 |
| Answering Indeed's own application questions | **Not ready — by design** | The question surface is not rendered on the listing page and the apply route is never entered (§4, §5) |
| Automated Indeed Apply | **Prohibited** | `docs/knowledge_graph/SAFETY_AND_POLICIES.md` S8b; Indeed's ToS prohibit it without written permission |
| Applying through the employer's ATS | **Possible in principle, not implemented** | The external surface is observed (`external_ats`), but the repo's exploration subsystem operates on `discovered_jobs`, and the Indeed board deliberately writes to `applied_jobs_tracking` — no bridge exists (§5) |

---

## 2. Observed route transitions

### 2.1 What the board observes (`LIVE-BROWSER`)

The board records every navigation it performs — requested URL *and* the
URL it actually landed on — in `IndeedBoard.route_transitions`
(`apps/jobboards/boards/indeed.py`), and the run summary prints them
(`[discover-only] ROUTES …`).

| Kind | Requested | Landed on | Note |
| --- | --- | --- | --- |
| `home` | `https://www.indeed.com/` | `https://in.indeed.com/?r=us` | Country redirect (India profile → `in.indeed.com`); the page shows the "create an account or sign in" prompt, i.e. the session is signed out |
| `search` | `https://www.indeed.com/jobs?q=<keyword>&l=<location>` | `…/jobs?q=…&l=…&vjk=<visitor token>` | Indeed appends its own `vjk` visitor key. `job_id_from_href` must **not** treat `vjk` as a job id (it does not — `MOCKED`, `test_visitor_token_in_search_url_is_not_a_job_id`) |
| `search` (page > 1) | `…/jobs?q=…&l=…&start=<10·(n-1)>` | same shape | Pagination offset |
| `detail` | `https://www.indeed.com/viewjob?jk=<id>` | same URL | No redirect observed for the four inspected listings |

`vjk` and the apply-route tokens are session-scoped, so they are
**redacted** in every committed artifact (`sanitize_url`).

### 2.2 What the listing page exposes (`LIVE-BROWSER` + `SAVED-FIXTURE`)

The JSON-LD `JobPosting` block on the listing page publishes these keys
(observed across four listings; the union):

```
@context @type applicantLocationRequirements baseSalary datePosted
description directApply employmentType hiringOrganization jobLocation
jobLocationType title validThrough
```

Two observations that matter for readiness:

* **`directApply`** is `true` for an Indeed-hosted application and
  `false` when the listing routes to the employer's own site.
* **`identifier` and `url` are absent** on the observed listings, so the
  detail identity cannot be taken from the JSON-LD. It is taken from the
  `jk=` query parameter of the URL instead — which is what
  `extract_indeed_job_detail` verifies
  (`expected_job_id` vs. the observed `jk=`).

---

## 3. Card accounting (reconciled)

### 3.1 The live run (`LIVE-BROWSER`)

```bash
JOBAGENT_INDEED_AUTHORIZED_BROWSER=1 venv/bin/python main.py \
    --boards indeed --discover-only --limit 3
```

* run id `disc-aac43e61b0`, exit code **0**, elapsed 153.8 s
* raw log: `data/indeed_runs/20261019T204046Z_discover_limit3.log`

```
[discover-only] SUMMARY run_id=disc-aac43e61b0 board=indeed discovered=8 recorded=0 \
  duplicates=8 rejected_non_remote=0 board_rejected=30 enriched=0 easy_apply=0 \
  external=0 errors=0 blocked=checkpoint elapsed=153.8s
[discover-only] CARDS dom_seen=51 parsed=51 unparsed=0 = duplicate_in_search=0 \
  + rejected_remote=30 + below_min_salary=0 + accepted=21 | accepted=21 = yielded=8 \
  + dropped_budget=13 | yielded=8 = discovered=8 (recorded=0 duplicates=8 \
  rejected_non_remote=0) + dropped_by_cap=0 | pages_rendered=4 pages_empty=8 \
  | reconciled=True
```

Every card ends in exactly one named outcome:

| Outcome | Count | Meaning |
| --- | --- | --- |
| `cards_seen` (DOM) | 51 | `div.job_seen_beacon` elements found |
| `cards_parsed` | 51 | produced a usable entry (id + title) |
| `cards_unparsed` | 0 | DOM cards with no usable id/title |
| `cards_duplicate_in_search` | 0 | same id already seen in this (keyword, location) pair |
| `cards_rejected_remote` | 30 | rejected by the remote-only gate (`board_rejected`) |
| `cards_below_min_salary` | 0 | stated salary under the configured threshold |
| `cards_accepted` | 21 | passed every board gate |
| `jobs_yielded` | 8 | handed to the run |
| `jobs_dropped_budget` | 13 | accepted but discarded by the board's own discovery budget |
| `dropped_by_cap` | 0 | yielded but discarded by the run-level cap |

Run-level: `jobs_yielded (8) = discovered (8) = recorded (0) + duplicates (8)`.

Two further facts from this run:

* **`recorded=0`**: all eight yielded listings were already in
  `applied_jobs_tracking`, so the run created no new row. The database
  still holds 12 Indeed rows / 12 distinct ids, all `status='discovered'`
  (`REAL-DB`).
* **`blocked=checkpoint`**: the run rendered **4** pages and **8** page
  attempts came back empty (no cards, no interstitial text); the last
  attempt was a Cloudflare "Just a moment…" interstitial, so the source
  stopped (`IndeedSessionBlocked`). No bypass was attempted.

### 3.2 The historical run `disc-870ad76689` — reconciled

The earlier report (2026-10-19 18:39 UTC) stated *"48 cards parsed, 27
remote-gate rejections, 3 recorded, 2 duplicates"* and left 16 cards
unaccounted for. With the outcome model now in place, those 48 cards
break down as:

| Outcome | Count | Basis |
| --- | --- | --- |
| `cards_rejected_remote` | 27 | the 27 `[indeed] rejected: Remote-only mode: …` lines in the run log |
| `cards_duplicate_in_search` + `cards_below_min_salary` | **13** | the two previously *silent* outcomes (within-search duplicate skip and the `min_salary` skip). The split between them is **not recoverable** from that run: the counters did not exist yet, and the two paths printed nothing. Both are now counted and reported. |
| `cards_accepted` | 8 | the summed "N new job(s)" lines |
| ↳ of which processed by the run | 5 | 3 recorded + 2 duplicates |
| ↳ of which dropped | 3 | by the board's per-pair discovery budget (and/or the run-level cap — indistinguishable in that log) |

48 = 27 + 13 + 8, and 8 = 5 + 3. The arithmetic is closed; the only
residual uncertainty is the *split* of the 13 between two categories
that were silent at the time. The new run shows both categories are
counted today.

### 3.3 A behaviour worth knowing (`LIVE-BROWSER` + source)

The board's discovery budget (`max_jobs_to_discover`, i.e. `--limit`)
is applied **per (keyword, location) search pair**, not per run: each
pair gets a fresh budget in `IndeedBoard.stream_jobs`. In run
`disc-aac43e61b0` that is why 13 accepted listings were dropped by the
budget while the run itself stayed well under the cap
(`dropped_by_cap=0`). `--limit 3` therefore means "at most 3 per
search combination", and the run-level cap in `main.py` is what finally
stops a run.

---

## 4. Application surface (read-only inspection)

Four already-discovered listings were opened in the operator's visible
Chrome profile and inspected **without clicking anything**
(`scripts/inspect_indeed_surface.py`, logic in
`apps/jobboards/boards/indeed_surface.py`).

| Listing | Company | Surface | `directApply` | Apply control | Target origin |
| --- | --- | --- | --- | --- | --- |
| `34d831dd8cdbce9e` | Changeis | **Indeed native** | `true` | "Apply now" (`data-testid=viewjob-indeed-apply`) | `smartapply.indeed.com` |
| `27b1c182c0c5b609` | Evolent Health | **External ATS** | `false` | "Apply on company site" (`data-testid=viewjob-apply`, a `<button>` with **no** `href`) | not in the DOM |
| `a08fd8dcdb349cc3` | Prelim | External ATS | `false` | same | not in the DOM |
| `be863b3ae8cb5be7` | Buildertrend Solutions, Inc. | External ATS | `false` | same | not in the DOM |

Facts that follow from the observation:

* **The listing page renders no application questions.** Every inspected
  page had exactly **2** form controls — the site's own search inputs
  ("What", "Where") — and **0** applicant-facing controls. The
  application question surface is only rendered after the apply control
  is activated.
* **Indeed's native apply is a separate origin.** The observed target is
  `https://smartapply.indeed.com/beta/indeedapply/applybyapplyablejobid?…`
  (`indeedApplyableJobId`, `iaUid`, `pingbackUrl`, `spn`). A session
  boundary therefore exists between the listing page and the apply
  surface, and the apply surface is a *different application* than the
  listing page.
* **External listings leave Indeed entirely.** The "Apply on company
  site" control is a button without an `href`; the destination is
  resolved by Indeed's own JavaScript. The questions therefore live on
  the employer's ATS, not on Indeed.

The sanitized observation of all four listings is committed as
`tests/fixtures/indeed_application_surface.json` (visitor/session
parameters redacted; no cookies, no tokens, no applicant data).

---

## 5. Question structures and the ontology / answer-source system

### 5.1 What was integrated

`apps/jobboards/boards/indeed_surface.py:question_rows()` maps every
observed applicant-facing control onto the **existing** ontology and
answer-source machinery:

| Layer | Used | Result per observed question |
| --- | --- | --- |
| Compiled ontology | `apps/knowledge/compilation/rules.py:CONCEPTS` | `canonical_concept` (e.g. `work_authorization`) |
| Answer source | the concept's own `source_type` / `source_key` | `answer_source_type` (`PROFILE_FIELD`, `PROFILE_DERIVED`, `USER_INPUT_REQUIRED`), `answer_source_key` (e.g. `work_authorized`) |
| Fact layer | `apps/knowledge/question_mapping.py:map_question_to_facts` | `canonical_fact_keys` (e.g. `identity.full_name`, `skill.python`) |
| Answer policy | `apps/knowledge/answering_policy.py:classify_answer_mode` | `answer_mode` (`AUTO_FILL` / `VERIFY` / `ASK_USER` / `DO_NOT_ANSWER`) and the reason |

A new shared helper,
`apps/knowledge/question_mapping.py:map_question_to_concept()`, exposes
the concept matcher to any provider adapter — it was not provider
specific before.

Nothing is answered here: a row states *where* an answer would come
from. A question that matches neither a concept nor a fact stays
`unresolved` and is therefore never auto-filled.

### 5.2 What is not integrated (and why)

**Zero Indeed application questions have been observed.** The question
surface is behind the apply control (§4), and this repository does not
enter it:

* the authorized browser mode is explicitly **discovery-only**
  (`docs/knowledge_graph/SAFETY_AND_POLICIES.md` S8b),
* automated Indeed Apply is prohibited by Indeed's Terms of Service
  without express written permission,
* opening the native apply surface would mean navigating to
  `smartapply.indeed.com` from the operator's session — an automated
  Indeed Apply access, not a read-only inspection.

The consequence is recorded as an explicit, machine-readable gap rather
than left silent:

```json
"surfaces": {
  "indeed_native": {"application_questions_observed": 0,
                    "question_coverage": "not_observed",
                    "note": "… is not entered by this repository, so its
                             questions are not observed."},
  "external_ats":  {"application_questions_observed": 0,
                    "question_coverage": "not_observed",
                    "note": "… the questions live on the employer's own
                             application form (ATS) …"}
}
```

(`provider_coverage()` in `apps/jobboards/boards/indeed_surface.py`,
exercised by `tests/test_indeed_surface_observation.py`.)

### 5.3 Answer-source readiness for the external-ATS family

The external-ATS family is the one the repository already covers: its
questions are ordinary ATS form questions, which the exploration
subsystem harvests (`data/application_exploration/`) and the compiler
maps onto the ontology (`data/knowledge/compiled/`). The compiled
ontology has **21 concepts**, each with its own answer source
(`data/knowledge/compiled/answer_sources.json`):

| Source type | Concepts | Source key present in `config/knowledge.json` |
| --- | --- | --- |
| `PROFILE_FIELD` | 14 | 6 — `experience_years`, `sponsorship_required`, `serving_notice_period`, `current_ctc`, `expected_hourly_rate`, `graduation_year` |
| `PROFILE_DERIVED` | 3 | 0 under the exact key (resolved through the fact layer / resolver) |
| `USER_INPUT_REQUIRED` | 4 | 0 — by definition these must be asked, never invented |

`python -m apps.knowledge.analytics.cli gaps` reports **0** knowledge
gaps and **0** conflicts in the current store; `… health` reports 412
legacy Q&A entries with a duplicate ratio of 0.002.

**This is the readiness statement for answering an Indeed-routed
external application:** the ontology and the answer sources are in place
and consistent; what is missing is the *observation* of the specific
questions, which requires opening the employer's form.

---

## 6. Blockers and next steps

| Item | State | Next step (operator) |
| --- | --- | --- |
| Indeed account session | `BLOCKED` by design | Signed out; `main.py --browser-login` opens the profile for a manual sign-in. Public cards are readable signed out. |
| Native Indeed Apply questions | `BLOCKED` by policy | Not entered. If they must be answered, that is a *decision*, not a bug: it requires a reviewed authorization for Indeed Apply plus a sanitized observation run. |
| External ATS questions | Possible, not implemented | The exploration subsystem operates on `discovered_jobs`; the Indeed board writes to `applied_jobs_tracking`. Bridging them is a separate, explicit decision (and the two persistence pathways are already a documented gap, `docs/knowledge_graph/KNOWN_ISSUES.md` #K8). |
| Repeated runs | `BLOCKED` by the site | HTTP 429 and Cloudflare interstitials. The source stops (`blocked=rate_limited` / `blocked=checkpoint`); a ~10 minute cooldown was needed. No bypass. |
| `min_salary` currency | `NOT-TESTED` as a policy question | The threshold is configured in INR (600 000) while Indeed returns USD for US listings. No threshold was invented or changed. |

### 6.1 Test evidence for this session

| Command | Result | Exit |
| --- | --- | --- |
| `venv/bin/python -m pytest -m "not (soak or e2e or integration)" -q` | 888 passed, 885 deselected, 29.35 s | 0 |
| `venv/bin/python -m pytest -m "contract" -q` | 132 passed, 1641 deselected, 1.34 s | 0 |
| `venv/bin/python -m pytest -m "integration" -q` | 495 passed, 1278 deselected, 1 warning, 75.38 s | 0 |
| `venv/bin/python -m pytest -m "e2e" -q` | 386 passed, 1387 deselected, 78.46 s | 0 |
| `venv/bin/python -m pytest -m "soak" -q` | 4 passed, 1768 deselected, 2004.75 s | 0 |

No failures, no skips, no retries. The one warning is the pre-existing
Django `RemovedInDjango60Warning` in `apps/runs/views.py`. The known
network flake (`test_browser_manager.py::test_discovery_and_application_profiles_are_isolated`,
`KNOWN_ISSUES.md` #K18) did not trigger. The profiles overlap and must
not be summed; the whole collection (1 773 tests) was executed.

---

## 7. Evidence index

| Artifact | Location |
| --- | --- |
| Live discovery log (counters, reconciliation) | `data/indeed_runs/20261019T204046Z_discover_limit3.log` |
| Surface observations (raw, runtime) | `data/indeed_runs/surface_<job_id>.json` |
| Surface observations (sanitized, committed) | `tests/fixtures/indeed_application_surface.json` |
| Observation code | `apps/jobboards/boards/indeed_surface.py`, `scripts/inspect_indeed_surface.py` |
| Card accounting code + counters | `apps/jobboards/boards/indeed.py` (`outcome_counters()`), `main.py` (`reconcile_discovery_counts`) |
| Regression tests | `tests/test_indeed_card_accounting.py`, `tests/test_indeed_surface_observation.py` |
| Approval-ledger isolation | `apps/applications/readiness.py`, `apps/applications/management/commands/approval_ledger.py`, `tests/test_approval_ledger_isolation.py` |
| Browser run history (previous session) | `docs/indeed_browser_run_report.md` |
