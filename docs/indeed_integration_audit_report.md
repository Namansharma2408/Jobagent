# Indeed Integration Audit Report

Date: 2026-10-18
Auditor: automated repository audit (JobAgent)
Status of live access: **NOT PERFORMED — blocked by platform terms and the
repository's fail-closed policy** (see Section 5).

> **SUPERSEDED (2026-10-20).** This report is kept as the record of the
> 2026-10-18 audit and is **not** rewritten. Since then the repository
> gained an **operator-enabled, human-supervised browser discovery route**
> for Indeed (`JOBAGENT_INDEED_AUTHORIZED_BROWSER=1`) with live evidence,
> while the generic ATS provider stayed fail-closed. For the current
> state see `docs/indeed_integration.md` (decision + failure
> classification) and `docs/indeed_browser_run_report.md` (live run
> evidence). Where this document says "no live access is performed", read
> it as "no live access was performed **by the default configuration**".

## 1. Executive summary

### What existed before the audit
- A full historical Indeed **board adapter** (`apps/jobboards/boards/indeed.py`)
  with SERP parsing, SmartApply-aware multi-tab apply flow, session
  detection, external-ATS routing, and field filling.
- A **discovery provider** (`apps/discovery/ats/indeed.py`) registered under
  `indeed`.
- Fail-closed guards (`IndeedAccessBlocked`, `assert_live_indeed_access_authorized`)
  already added to every live entry point, plus `main.py` board dropping and a
  disabled seeded source.
- Evidence document `docs/indeed_integration.md` recording the legal/ToS
  basis for disabling live access.
- Offline SERP fixture `indeed.html` (16 cards) and pure parsing helpers.
- Tests `tests/test_indeed_integration.py`, `tests/test_ats_indeed.py`,
  plus Indeed sections in `tests/test_board_adapters.py`.

### What was broken
- No live defect was confirmed because live access is intentionally blocked.
  The integration is deliberately disabled; no Indeed network call is permitted.
- No offline parsing defect was found: `parse_search_html` extracts 16/16
  cards from `indeed.html`, and `_extract_cards`/`_parse_card` work against
  DOM-shaped fakes.

### What was already working
- Offline SERP parsing and normalization helpers.
- Fail-closed contract: `IndeedBoard.login`, `stream_jobs`, `apply_to_job`,
  and `IndeedApplyFlow.run` raise `IndeedAccessBlocked` before touching any
  browser context (verified by tests with an exploding context).
- Discovery provider raises non-retryable `ATSAuthorizationError`
  (classified `provider_restriction`), escalates source health to `failing`,
  and never touches the network.
- Isolation: other sources continue to succeed when Indeed fails.
- Application safety: `auto_submit` defaults remain intact; no submit path
  is reachable because live entry points are guarded.

### What was changed
- No production code changes were made in this audit. The fail-closed design
  and offline helpers were verified intact.
- This report file was added: `docs/indeed_integration_audit_report.md`.

### Current readiness assessment
`BLOCKED_BY_PLATFORM_OR_ENVIRONMENT`. The integration is intentionally
disabled for legal/ToS reasons; live discovery and application are not
permitted. Offline parsing helpers remain available for fixtures only.

## 2. Repository baseline

- Branch: `master`.
- Pre-existing uncommitted changes: large (repository already in a heavily
  modified state, including browser profile cache churn and the Indeed
  fail-closed change set). No reset or destructive cleanup was performed.
- Indeed-relevant pre-existing changes included the guard additions in
  `apps/jobboards/boards/indeed.py`, the disabled provider in
  `apps/discovery/ats/indeed.py`, the updated tests, `main.py` board
  dropping, and `docs/indeed_integration.md`.
- Files inspected (Indeed-relevant):
  - `apps/jobboards/boards/indeed.py`
  - `apps/discovery/ats/indeed.py`
  - `apps/discovery/ats/types.py`, `base.py`
  - `apps/discovery/sources/engine.py`, `registry.py`
  - `apps/browser/manager.py`
  - `main.py`
  - `data/job_sources_seed.json`
  - `docs/indeed_integration.md`
  - `tests/test_indeed_integration.py`, `tests/test_ats_indeed.py`,
    `tests/test_board_adapters.py`
  - `indeed.html` (root fixture)
- Files modified/added by this audit:
  - `docs/indeed_integration_audit_report.md` (added)
- Overlapping changes avoided: none; no production source files were edited.

## 3. Function-level code inventory

| Component | Existing implementation | Callers | Dependencies | Test coverage | Initial assessment |
|---|---|---|---|---|---|
| `assert_live_indeed_access_authorized` | Always raises `IndeedAccessBlocked` | `IndeedBoard.login/stream_jobs/apply_to_job`, `IndeedApplyFlow.run` | none | `test_indeed_integration.py` | Verified (offline) |
| `IndeedBoard._parse_card` | DOM card -> dict | `_extract_cards` | Playwright locators | `test_board_adapters.py` | Verified (offline) |
| `IndeedBoard._extract_cards` | iterate CARD_SELECTORS | `stream_jobs` (guarded) | Playwright | `test_indeed_integration.py` | Verified (offline) |
| `build_search_url` | query params + start paging | `_build_search_url` | urllib | `test_board_adapters.py` | Verified |
| `parse_search_html` | bs4 SERP parser | tests/fixtures | bs4 | `test_indeed_integration.py` | Verified (16/16 cards) |
| `card_dict_to_job` | dict -> JobCard | callers | JobCard, parse_salary | indirect | Verified |
| `IndeedApplyFlow._detect_state` | challenge/success/etc | `run` (guarded) | Playwright | `test_indeed_integration.py` | Verified (offline helpers) |
| `IndeedApplyFlow._fill_visible_fields` | form filling | `run` (guarded) | Playwright | `test_indeed_integration.py` | Verified (offline helpers) |
| `IndeedApplyFlow._click_and_capture` | popup capture | `run` (guarded) | Playwright | historical tests removed | Not live-tested |
| `IndeedProvider.discover_jobs` | raises ATSAuthorizationError | discovery engine | none (no network) | `test_ats_indeed.py` | Verified |
| `IndeedProvider.normalize_posting` | returns None | engine | none | `test_ats_indeed.py` | Verified |
| `_drop_blocked_boards` (main.py) | drops indeed from board list | main entry | indeed module | indirect | Verified |

Shared functions reused: `JobCard`, `parse_salary`, `check_job_remote`,
`detect_application_provider` (external ATS), `request_user_answer` (HITL).

## 4. Architecture and execution flow

Actual call graph (live path is blocked at entry):

- CLI/scheduler -> `main.py` -> `_drop_blocked_boards` removes `indeed`
  before browser/auth startup; exits code 2 if no runnable board remains.
- Discovery engine -> source registry -> `IndeedProvider.discover_jobs`
  raises `ATSAuthorizationError` (non-retryable) -> classified
  `provider_restriction` -> source health escalates to `failing` on first run.
- Board path (guarded): `IndeedBoard.login/stream_jobs/apply_to_job` ->
  `assert_live_indeed_access_authorized` raises before `_ensure_page`.
- Apply path (guarded): `IndeedApplyFlow.run` raises before any navigation.

Offline-only surfaces remain callable for fixtures:
`parse_search_html`, `card_dict_to_job`, `_parse_card`, `_extract_cards`,
`_build_search_url`, URL/id/state/salary helpers.

## 5. Actual browser investigation

- **Live navigation to Indeed was NOT performed.** Reason: Indeed's Terms of
  Service prohibit automated access/scraping/automated Indeed Apply without
  express written permission; `robots.txt` disallows `/viewjob`, `/rc/`,
  `/pagead/` for all agents; and the repository's verified decision
  (`docs/indeed_integration.md`) is fail-closed. Performing automated
  browsing would violate both the platform terms and the project's own
  safety boundary. The task's acceptance criteria explicitly allow a
  concrete blocker to be documented in place of live inspection.
- Browser infrastructure itself was verified to launch (Chromium, headless,
  `about:blank`) successfully; persistent profile management exists via
  `apps/browser/manager.py` (`discovery_context` / `application_context`).
- No session classification, DOM observation, search execution, detail
  inspection, or popup capture was performed against Indeed.
- No screenshots or DOM snapshots of Indeed were collected (by design, to
  avoid automated access and PII exposure).

## 6. Selector and extraction audit

Offline evidence from `indeed.html` (16 cards):

| Required field/control | Current selector | Fixture evidence | Live evidence | Fallback | Result |
|---|---|---|---|---|---|
| Result card | `div.job_seen_beacon` | 16 cards | none (blocked) | none | Verified offline |
| Title link | `a.jcs-JobTitle` / `h3.jobTitle a` / `h2.jobTitle a` / `a[href*='jk=']` | present | none | multiple | Verified offline |
| Job id | `data-jk` then `jk=` in href | present on anchors | none | href | Verified offline |
| Company | `span[data-testid='company-name']`, `.companyName` | present | none | none | Verified offline |
| Location | `div[data-testid='text-location']`, `.companyLocation` | present | none | none | Verified offline |
| Salary | salary snippet selectors + regex fallback | some cards | none | regex | Verified offline |
| Apply control | `#indeedApplyButton`, role/selector fallbacks | not in fixture | none | text match | Not live-verified |

No selector defects were confirmed against live DOM because live DOM was
not accessed. Historical selectors remain as documented.

## 7. Application-flow investigation

- No live application flow was exercised (safety constraint + platform
  block). The historical flow code (SmartApply popup capture, external ATS
  routing, field filling, HITL pause, `auto_submit=false` gating) remains
  in the module but is unreachable behind the guard.
- Safeguards preserved: `auto_submit` default false, per-job approval,
  readiness gates, idempotency, state machine, submission verification are
  untouched by this audit.
- External ATS routing logic (`is_external_application_url`,
  `detect_application_provider_safe`) remains available for reuse.

## 8. Reliability and safety

- Rate limiting/pacing: Indeed provider performs no requests; no rate-limit
  interaction. Board path never runs.
- Authentication: no login attempted.
- Retry/circuit-breaker: `ATSAuthorizationError` is non-retryable
  (`retryable=False`); classified fatal; source health escalates to
  `failing` on first run; no retry storm.
- Idempotency: discovery dry-run produces no DB writes and no health
  mutation (tested).
- Isolation: other sources succeed when Indeed fails (tested).
- No real application was submitted during this audit.

## 9. Fixes implemented

None beyond verification. The fail-closed design was already in place and
was confirmed intact. No code defects requiring change were identified in
offline helpers.

## 10. Test results

Commands executed:
- `python -m pytest tests/test_indeed_integration.py tests/test_ats_indeed.py -q`
  -> 33 passed.
- `python -m pytest tests/test_board_adapters.py -q` -> 23 passed.
- `python -m pytest tests/test_indeed_integration.py tests/test_ats_indeed.py tests/test_board_adapters.py tests/test_browser_manager.py tests/test_discovery_identity.py tests/test_integration_flow.py -q`
  -> 70 passed.
- Browser launch smoke (Chromium, headless, `about:blank`) -> success.

No tests skipped or weakened. No live Indeed tests exist by design.

## 11. Remaining limitations

- Confirmed bugs: none identified (offline).
- Platform restrictions: Indeed ToS/robots.txt prohibit automated access;
  no authorized job-seeker search API; fail-closed guards are intentional.
- Environmental blockers: none for offline work; live access blocked by
  platform policy.
- Features not implemented: live discovery, live detail enrichment,
  live apply (intentionally not implemented).
- Features implemented but not tested live: popup capture, external redirect
  handling, form filling (covered only by unit-level FakePage tests
  historically; current tests focus on fail-closed contract).
- Features verified offline only: SERP parsing, URL/id/salary helpers,
  state detection helpers, fail-closed contract, discovery provider
  contract and engine classification.
- Features verified in actual browser: none for Indeed (by design).

## 12. Operational instructions

- Configuration: Indeed source row is seeded `enabled=false`
  (`data/job_sources_seed.json`, priority 950). Do not enable without
  written Indeed authorization.
- Commands: `main.py` drops `indeed` from `--boards` automatically; mixed
  lists continue with remaining boards; exits code 2 if nothing runnable.
- Discovery-only execution never initializes submission machinery for
  Indeed because the provider fails closed.
- Troubleshooting: an `IndeedAccessBlocked` / `ATSAuthorizationError`
  (`provider_restriction`) is expected and correct, not a bug.
- Safe rerun: keep guards; run offline tests only.
- Recognizing restrictions: any `IndeedAccessBlocked`, challenge page, 403,
  or `provider_restriction` status indicates the platform boundary.

## 13. Final readiness assessment

`BLOCKED_BY_PLATFORM_OR_ENVIRONMENT`

Justification: The repository deliberately disables all live Indeed flows
based on Indeed's Terms of Service and robots.txt, and no authorized
job-seeker search API exists. Offline parsing helpers remain functional and
tested. No real application was submitted. The integration must not be
classified as ready for discovery or application submission.