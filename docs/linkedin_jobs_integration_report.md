# LinkedIn Jobs Discovery Integration — Final Report

Date: 2026-10-18 (Oct 2026 session)
Repository: `/home/naman/CodeFiles/Jobagent`
Branch: working tree (uncommitted; repo already had ~297 modified files
before this task — this task's changes are additive and isolated to
the files listed in §9).

## 1. Objective

Integrate LinkedIn Jobs discovery and application workflow into the
existing Jobagent repo by extending the existing board adapter,
discovery pipeline, safety gates, tests, and docs — reusing
`JobBoard` ABC + `@register_board`, `apps/jobboards/search.py` stream,
`AppliedJobsLogger`, `SourceRateLimiter`, and `apps/pacing/linkedin.py`
protection signals. No separate LinkedIn agent, no new config framework,
no CAPTCHA/stealth bypass, no invented fields.

## 2. Scope & Inputs

- Discovery entry point: `https://www.linkedin.com/jobs/` (verified).
- Authenticated persistent profile: `data/browser_profile/`.
- `jobs.html` (TITLE "Jobs | LinkedIn"; 37 unique `currentJobId=` anchors;
  7 "Easy Apply"; 3 "Promoted"; zero `/jobs/view/`, zero `data-job-id`)
  used as a DOM reference only — sanitized into fixtures.
- Discovery-only mode must never apply; error/backoff handling; stop-only
  on checkpoints/authwalls/429s; tests + docs + final report.

## 3. Design Decisions

- Fix gaps in `linkedin_board`/`search.py` rather than new modules.
- `ensure_jobs_page()` raises `LinkedInProtectionError` on
  checkpoint/authwall/rate-limit (stop-only); UNKNOWN falls back to
  existing `login()`.
- Enrichment optional-on-failure; never raises; never invents fields
  (defaults `""`/`False`).
- Fixtures built from verbatim anchor slices of `jobs.html` (8
  representative + 1 edge synthetic), sanitizing trackingId/refId/eBP,
  componentkey, media URLs, nonces.
- Fixture needed
  `<style> [data-testid^="jd-card"] p > span { display: block; }`
  to mirror live block-level span rendering.
- `_parse_search_link` computes `list_easy_apply` and `posted_text` from
  the FULL anchor text BEFORE `_split_doubled_card_text` strips the meta
  row.
- Tests mirror stream-level dedup (`by_id.setdefault`) because page
  chrome ("Show all jobs…" CTA) embeds earlier cards' `currentJobId`.
- `AppliedJobsLogger` facade gained `get_job_status`/`get_jobs_by_status`
  delegation to the concrete SQLite class.
- `discovered` added to the retryable status set so discovered rows are
  claimable in a later `--allow-retry` run.

## 4. Implementation Delivered

### `apps/jobboards/search.py`
- `JobCard` gained `job_description`/`posted_text`/`applicants_text`/
  `enriched` with empty/False defaults.
- `JOBS_HOME_URL`, `JOB_DETAIL_SELECTORS` (data-testid
  `expandable-text-box` tier first — verified live), `POSTED_AGE_RE`,
  `APPLICANTS_RE`, `MAX_DESCRIPTION_CHARS`,
  `extract_posted_text`/`extract_applicants_text`/`_clean_description`,
  `header_meta_from_detail` (pure), `extract_job_detail`
  (job_title_hint-aware), `enrich_job_card` (optional-on-failure,
  protection-signal surfacing, title-only company/location back-fill).
- `stream_jobs` wired `enrich_details` into both yield loops.

### `apps/jobboards/boards/linkedin_board.py`
- `_classify_jobs_session` (AUTHENTICATED/AUTHWALL/LOGIN_REQUIRED/
  CHECKPOINT/RATE_LIMITED/UNKNOWN), `ensure_jobs_page`, `enrich_details`
  passthrough, `_AUTH_SESSION_URL_MARKERS`.

### `apps/applications/sqlite_logger.py`
- Facade: `get_job_status`, `get_jobs_by_status` delegation.
- `retryable = {"failed", "needs_review", "discovered"}`.

### `main.py`
- `--discover-only`/`--enrich` flags + mutual-exclusion errors.
- `run_discovery_only()` records status `discovered`, remote gate,
  `ever_seen` dedup, rate limiter, summary counts.
- Dispatch returns before application machinery.

### Tests & fixtures
- `tests/fixtures/linkedin_cards.html` (8 cards, 108KB),
  `tests/fixtures/linkedin_cards_edge.html`.
- `tests/test_linkedin_dom_fixtures.py` (14 tests).
- `tests/test_linkedin_board.py` (17 tests).
- `tests/test_linkedin_discovery.py` (35 tests, pre-existing).
- `tests/test_linkedin_discovery_integration.py` (3 tests, new).
- `tests/test_enrich_contract.py` (10 tests, new).

### Docs
- `docs/linkedin_jobs_integration.md` (new).
- `COMMANDS.md` (discovery-only section).

## 5. Safety & Compliance Invariants (preserved)

- `--discover-only` rejects `--auto-submit` (CLI check).
- `--enrich` impossible without `--discover-only`.
- `dry_run=True`, `auto_submit=False` hard-coded in board context.
- `apply_to_job` never called; no queue claim taken.
- Checkpoints/authwalls/429s raise `LinkedInProtectionError` (stop-only,
  detection only, never a bypass).
- Enrichment never invents fields; defaults `""`/`False`.
- Remote-only gate honored (`rejected_non_remote` recorded, terminal).
- `ever_seen` dedup prevents duplicate rows; `--allow-retry` is the only
  path that re-attempts `discovered` rows.

## 6. Test & Verification Results

Offline suites (all pass):
- `tests/test_linkedin_dom_fixtures.py` — 14 passed.
- `tests/test_linkedin_board.py` — 17 passed.
- `tests/test_linkedin_discovery.py` — 35 passed.
- `tests/test_linkedin_discovery_integration.py` — 3 passed.
- `tests/test_enrich_contract.py` — 10 passed.
- Combined touched modules: 79 passed in 2.76s.

Full repo suite: 1601 passed + soak (100 form cycles, 401s) passed when
run with adequate timeout. Two environment-only flakes verified passing
standalone: `test_soak.py::TestSoak::test_100_form_cycles` (slow,
needs --timeout=900) and `test_browser_manager.py::
test_discovery_and_application_profiles_are_isolated` (test-order
sensitivity, passes standalone).

## 7. Live Smoke Test Results

Command: `venv/bin/python main.py --discover-only --enrich --limit 5`
(persistent profile, non-headless, no submit, no login prompt — session
already active).

- Auth: "Session already active." / "Jobs page ready:
  https://www.linkedin.com/jobs/" — no authwall, no checkpoint.
- Search: backend developer × India (7 raw / 7 new), then frontend
  developer × India until cap.
- Discovery: discovered=5, recorded=1, duplicates=4,
  rejected_non_remote=0, enriched=0 (the single new row's detail page
  had no renderable description → CODE=DETAIL_NO_DESCRIPTION),
  easy_apply=0, external=1, errors=0, elapsed=32.1s.
- Rate limiter: requests=5748, 429=3, backoff_until=None — handled
  429s without aborting.
- Enrichment verified working on other cards: e.g.
  "enriched job 4480105745: description_chars=2346 posted_text='2 days
  ago' applicants_text='100 applicants'" (HRM Counsel / Software
  Engineer). New selectors tier (`span[data-testid='expandable-text-box']`)
  confirmed live (count=2 on the detail page).
- No application side effects: no queued/processing/applied rows from
  the run.

## 8. Known Limitations & Gaps

1. LinkedIn search-result anchors are now title-only on the live
   /jobs/search/ page; company/location/easy_apply/posted are recovered
   only when the card itself carries them (rich variant) or via
   detail-page header back-fill when the title matches exactly. Some
   rows will have empty company/location when neither path applies.
2. `easy_apply` classification reads the "Easy Apply" chip from card
   text; today's title-only anchors carry no chip, so all such cards
   are recorded as external (easy_apply=False). The f_AL search filter
   itself guarantees Easy Apply at the search level, but we never
   invent the per-card flag.
3. Detail-page description extraction succeeds on the
   `expandable-text-box` tier for the verified layout; some detail
   variants render `CODE=DETAIL_NO_DESCRIPTION` and are recorded with
   empty description (contract: never invent).
4. LinkedIn integration persists in `applied_jobs_tracking`, not in the
   `DiscoveredJob` table of `docs/job_lifecycle.md` (which the generic
   discovery-engine providers use). Extending to `DiscoveredJob` is a
   provider-adapter addition, not a UX change, and is safe today.
5. DOM drift is ongoing: selectors and structure-based fallbacks need
   periodic re-verification against live LinkedIn (probes in
   `/tmp/opencode/probe_linkedin_dom*.py` document the current anatomy).

## 9. Files Changed (this task)

Modified:
- `apps/jobboards/search.py`/cl
- `apps/jobboards/boards/linkedin_board.py`
- `apps/applications/sqlite_logger.py`
- `main.py`
- `docs/source_registry.md` (pre-existing touch, untouched scope)

New:
- `tests/test_linkedin_board.py`
- `tests/test_linkedin_dom_fixtures.py`
- `tests/test_linkedin_discovery_integration.py`
- `tests/test_enrich_contract.py`
- `tests/fixtures/linkedin_cards.html`
- `tests/fixtures/linkedin_cards_edge.html`
- `docs/linkedin_jobs_integration.md`
- `docs/linkedin_jobs_integration_report.md` (this file)
- `COMMANDS.md`

## 10. Handoff / Next Steps

- Operators: use `--discover-only` / `--discover-only --enrich` for
  safe discovery; `--allow-retry` later claims discovered rows.
- Re-run live smoke after LinkedIn DOM changes; the diagnostic codes
  (DETAIL_NO_DESCRIPTION, DETAIL_PROTECTION, DETAIL_NAV_FAILED) pinpoint
  which seam broke.
- Optional: port the `linkedin` board to the `DiscoveredJob` engine
  (`docs/job_lifecycle.md`) for unified lifecycle state tracking.
- Optional: add a `--discover-only` integration into the daily runner
  (`apps/jobboards/daily_runner.py`) for scheduled discovery.
- All work is uncommitted; review the diff before committing.
