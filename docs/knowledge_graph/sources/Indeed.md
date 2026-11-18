---
kind: source
generated: false
status: maintained
evidence_type: verified_from_source
---

# Source — Indeed (disabled, fail-closed)

Indeed is implemented in **two** places, both of which are closed by
default and open only behind an explicit operator switch.

## Why it is closed

Recorded in `docs/indeed_integration.md` and `docs/indeed_integration_audit_report.md`,
and restated in the module docstrings:

- Indeed's Terms of Service prohibit automated access ("bots, scrapers,
  spiders, AI or Agentic AI") without express written permission.
- `robots.txt` disallows `/viewjob`, `/rc/` and `/pagead/` for all
  agents, and automating Indeed Apply is separately prohibited.
- No authorized job-seeker search API exists for this application. The
  public Job Search (Publisher) API is legacy and no longer documented
  for new integrations; the interfaces Indeed documents today are
  employer/ATS/advertiser-side (Job Sync, Indeed Apply, Candidate/Disposition
  Sync, Sponsored Jobs).
- The Indeed MCP server is job-seeker-facing but is a beta
  "Claude Connector"-only integration authenticated with the job
  seeker's own Indeed login — it is not provisioned for this
  application.
- Indeed's Developer Agreement requires Indeed's **written approval**
  before first use.

## A1 — The ATS provider is a boundary, not a transport

`apps/discovery/ats/indeed.py` — registered as
`@register_ats_provider("indeed")`.

- It performs **no network calls, ever**. There is no endpoint URL, no
  credential handling, nothing to scrape.
- `discover_jobs()` raises `ATSAuthorizationError` — non-retryable,
  classified as `PROVIDER_RESTRICTION` — so wiring Indeed into discovery
  fails *observably*: one attempt, the source health escalates to
  `failing` immediately, and an actionable log line is produced instead
  of burning retries or inventing data.
- The seeded Indeed row in `data/job_sources_seed.json` is
  `enabled=False`. Enabling it by hand is the only way to reach the
  provider, and it will fail closed with the reason.

## A2 — The browser adapter is opt-in and human-supervised

`apps/jobboards/boards/indeed.py` — registered as a board.

Two **independent** guards exist, on purpose:

| Guard | Switch | Default |
| --- | --- | --- |
| Discovery | `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1` | off |
| Submission | `JOBAGENT_INDEED_AUTHORIZED_APPLY=1` | off |

Enabling discovery therefore **never** enables automated Indeed Apply.

```python
indeed_authorized_browser_enabled()   # apps/jobboards/boards/indeed.py
indeed_authorized_apply_enabled()     # apps/jobboards/boards/indeed.py
assert_live_indeed_access_authorized()
assert_indeed_apply_authorized()
```

Both switches read the environment variable first and fall back to
`settings.indeed_authorized_browser` / `settings.indeed_authorized_apply`
(`apps/core/config.py`). Both default to false.

## A3 — What the browser route actually does

`IndeedBoard.stream_jobs` drives the operator's visible Chrome session:

1. `login()` navigates to the Indeed home page and **classifies** the
   session (`classify_indeed_session`). It never types credentials.
2. Each search navigates to the URL built by `build_search_url` and waits
   for result cards (`div.job_seen_beacon`).
3. The rendered page is classified again. A page that rendered its cards
   is usable; a page that did not is classified as
   `checkpoint` / `access_denied` / `rate_limited` / `login_required`.
4. Cards are parsed with the existing `_parse_card` and normalised with
   `normalize_job_url` (tracking-laden `/rc/clk` and `/pagead/clk` hrefs
   are never persisted).
5. The remote-only gate (`check_job_remote`) and the configured
   `min_salary` threshold are applied.
6. With `--enrich`, each listing is opened in its **own tab**
   (`enrich_job_card`) and the observed fields are merged. The detail
   page is verified against the listing id (`jk=`), and a mismatch
   (`identity_mismatch`) merges nothing.
7. `main.run_discovery_only` records the card in `applied_jobs_tracking`
   with status `discovered`.

A restriction stops the source for the run: `IndeedSessionBlocked`
(checkpoint / access denial) and `SourceRateLimited` (HTTP 429) both
propagate out of `stream_jobs` and are reported by `main` as
`blocked=checkpoint` / `blocked=rate_limited`. There is no bypass, no
stealth and no proxy evasion.

## A4 — Card accounting is exactly reconcilable (2026-10-19/20)

`IndeedBoard.outcome_counters()` counts **every** card outcome. Two
outcomes used to be silent (the within-search duplicate skip and the
`min_salary` skip), which made a run impossible to explain from its
printed numbers.

| Counter | Meaning |
| --- | --- |
| `cards_seen` / `cards_parsed` / `cards_unparsed` | DOM cards, usable entries, entries that could not be parsed |
| `cards_duplicate_in_search` | the id was already seen in this (keyword, location) pair |
| `cards_rejected_remote` | rejected by the remote-only gate (also `board.rejected_count`) |
| `cards_below_min_salary` | stated salary under the configured threshold |
| `cards_accepted` | passed every board gate |
| `jobs_yielded` / `jobs_dropped_budget` | handed to the run / discarded by the board's discovery budget |
| `pages_rendered` / `pages_empty` | pages that rendered cards / pages that rendered none |

`main.py:reconcile_discovery_counts()` checks the three identities
(`cards_parsed` = the four outcome buckets; `cards_accepted` =
`jobs_yielded` + `jobs_dropped_budget`; `jobs_yielded` = `discovered` +
`dropped_by_cap`) and the run prints `reconciled=True|False`.

**Known behaviour:** the board's discovery budget (`--limit`) is applied
**per (keyword, location) search pair**, not per run, because each pair
is streamed by a separate `stream_jobs` call. The run-level cap in
`main.run_discovery_only` is what finally stops a run.

## A5 — Observed routes and the application surface (2026-10-19/20)

`IndeedBoard.record_route()` records every navigation (requested URL
*and* the URL it landed on); `main` prints them as `[discover-only]
ROUTES …`. Observed:

| Kind | Requested | Landed |
| --- | --- | --- |
| home | `https://www.indeed.com/` | `https://in.indeed.com/?r=us` (country redirect) |
| search | `https://www.indeed.com/jobs?q=…&l=…` | same, plus Indeed's own `vjk` visitor token |
| detail | `https://www.indeed.com/viewjob?jk=<id>` | same |

`apps/jobboards/boards/indeed_surface.py` observes the **application
surface** of a listing read-only (no click, no typing, no submit):

* the JSON-LD `JobPosting` keys the page publishes (observed union:
  `applicantLocationRequirements baseSalary datePosted description
  directApply employmentType hiringOrganization jobLocation
  jobLocationType title validThrough` — note: **no** `identifier` and
  **no** `url`, so the detail identity comes from the `jk=` parameter);
* the apply control: "Apply now" (`directApply=true`, target
  `smartapply.indeed.com`) or "Apply on company site" (`directApply=false`,
  a `<button>` with **no** `href`, so the destination is resolved by
  Indeed's JavaScript and leaves Indeed);
* every form control the page renders.

**The listing page renders no application questions** (only the site's
own two search inputs), because the question surface is behind the apply
control. That control is never entered, so Indeed's own questions are
**not observed** — recorded explicitly as
`question_coverage: "not_observed"` in `provider_coverage()`.

`question_rows()` maps an observed question onto the existing ontology
(concept), the concept's **answer source** (`source_type`/`source_key`),
the canonical fact keys and the answer mode. The concept matcher is now
shared: `apps/knowledge/question_mapping.py:map_question_to_concept()`.

## What happens in practice

| Situation | Behaviour |
| --- | --- |
| `main.py --boards indeed` with the switch off | `_drop_blocked_boards` (`main.py`) prints the reason and skips the board. An Indeed-only run exits non-zero **without launching a browser** |
| `main.py --boards indeed` with the switch on | The board is treated as runnable for **human-supervised discovery only** |
| The ATS provider is invoked | `ATSAuthorizationError`; no network call |
| A live Indeed flow is attempted while closed | `IndeedAccessBlocked` is raised |
| Application submission is attempted | `IndeedAccessBlocked` (`APPLY_BLOCKED_MESSAGE`) unless **both** switches are on; this repository never enables the apply switch |
| The Indeed session is signed out | Reported by `login()`; discovery continues on the public result cards. Credentials are never typed |
| Indeed itself answers with a checkpoint / denial / rate limit | `IndeedSessionBlocked` (distinct from the code-level guard), carrying `state` and `retryable`; `main` reports `blocked=checkpoint` / `blocked=rate_limited` |
| The operator closes the visible browser | `IndeedBrowserClosed`; `main` reports `blocked=browser_closed` and stops |

## Credential handling

This module **never types credentials into a login form**. When a session
is missing, the browser is left visible and the operator signs in
manually with `python main.py --browser-login`.

## What still works offline

The parsing surfaces are pure functions over the repository's
`indeed.html` fixture and remain usable without a browser:

- `parse_search_html(html, keyword)` and `card_dict_to_job(entry, keyword)`
- `IndeedBoard._parse_card`, `_extract_cards`, `_build_search_url`
- `job_id_from_href`, `job_id_from_data_jk`, `extract_job_id`,
  `canonical_job_url`, `normalize_job_url`
- `is_challenge_text`, `is_expired_text`, `is_already_applied_text`,
  `is_success_text`, `is_external_application_url`

## Tests

| Test | Focus |
| --- | --- |
| `tests/test_indeed_integration.py` | The fail-closed guards (switch off), the authorization switches, the offline parsing |
| `tests/test_indeed_browser_discovery.py` | Both switches, the session classifier, detail extraction, enrichment merge and remote-only gate |
| `tests/browser/test_profile_policy.py` | Fixed profile policy shared by Indeed and other browser workflows |
| `tests/test_indeed_discovery_persistence.py` | The discovery-only persistence chain: recording, dedup, sparse updates, enriched descriptions, no application side effects |
| `tests/test_indeed_card_accounting.py` | The card-outcome counters and the reconciliation identities |
| `tests/test_indeed_surface_observation.py` | The read-only application-surface observation, its sanitization and the ontology / answer-source mapping |
| `tests/test_ats_indeed.py` | The ATS provider boundary |

## Verification status

| Claim | Status |
| --- | --- |
| Both modules are closed by default | `verified_from_source` + `verified_by_test` |
| The ATS provider makes no network call | `verified_from_source` (there is no URL in the module) |
| The browser adapter needs two separate switches | `verified_from_source` + `verified_by_test` |
| Submission stays closed even when discovery is enabled | `verified_by_test` (`test_apply_stays_blocked_when_only_discovery_is_enabled`) |
| The adapter never types credentials | `verified_by_test` (`test_module_never_automates_credential_entry`) |
| Indeed's current Terms of Service and `robots.txt` | `documented_not_recently_verified` — recorded in `docs/indeed_integration.md` on 2026-10-17; re-verify before relying on the legal reasoning |
| The live DOM layout (search cards, job detail, JSON-LD `JobPosting`) | `verified_against_live_browser` — 2026-10-19/20, see `docs/indeed_browser_run_report.md` |
| The live session behaviour (Cloudflare interstitial, HTTP 429) | `verified_against_live_browser` — 2026-10-19/20 |
| The card accounting reconciles exactly | `verified_against_live_browser` (run `disc-aac43e61b0`, `reconciled=True`) + `verified_by_test` (`tests/test_indeed_card_accounting.py`) |
| The route transitions (home → search → detail) | `verified_against_live_browser` — 2026-10-19/20 (`[discover-only] ROUTES …`) |
| The application-surface classification | `verified_against_live_browser` + `verified_against_fixture` (`tests/fixtures/indeed_application_surface.json`) |
| Indeed's own application questions | **not observed** — the apply route is never entered (S8b); the gap is recorded as `question_coverage: "not_observed"` |

## Existing documentation

- `docs/indeed_integration.md` — the integration decision and the
  verification record.
- `docs/indeed_integration_audit_report.md` — the audit.
- `docs/indeed_browser_run_report.md` — the browser run report.
- `docs/indeed_readiness_report.md` — the readiness report (routes,
  application surface, question coverage, answer-source readiness).

## Related

- [[docs/knowledge_graph/decisions/ADR-0005]] — the fail-closed decision.
- [[docs/knowledge_graph/decisions/ADR-0007]] — a refused source is paused,
  not retried. Its historical CDP attach proposal is no longer supported.
- [[docs/knowledge_graph/SOURCE_REGISTRY]] — the registry entry.
- [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S10 — protection handling.
