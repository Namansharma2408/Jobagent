# Indeed Integration — Verification Record and Fail-Closed Decision

Date of verification: **2026-10-17** (legal/robots evidence),
**2026-10-19/20** (browser-mode behaviour).
Status: **DISABLED BY DEFAULT (fail-closed)**. No live Indeed call happens
unless an operator explicitly enables the authorized browser mode. This
document is the evidence record behind that decision and the checklist for
ever changing it.

## 1. Decision (short version)

Indeed offers **no authorized job-seeker search/job-listing interface**
that this application may use. Every interface Indeed documents today is
employer/ATS/advertiser-side, and Indeed's own terms prohibit automated
access to its consumer site without express written permission.
Therefore:

- No scraping, endpoint guessing or bot-detection evasion is implemented
  for Indeed. The retired Publisher API endpoint is not used either.
- The existing Indeed **board adapter** keeps its verified offline SERP
  parsing helpers, and exposes a **human-supervised browser discovery
  route** that is closed unless the operator sets
  `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1`. While closed, every live entry
  point refuses to run: `IndeedBoard.login`, `IndeedBoard.stream_jobs`,
  `IndeedBoard.apply_to_job` and `IndeedApplyFlow.run` all raise
  `IndeedAccessBlocked` before touching a browser context
  (`apps/jobboards/boards/indeed.py`).
- **Submission is a second, separate switch**
  (`JOBAGENT_INDEED_AUTHORIZED_APPLY=1`, default off). Enabling browser
  discovery therefore never enables automated Indeed Apply.
- A **discovery provider** (`apps/discovery/ats/indeed.py`) is registered
  under the name `indeed` but has **no capabilities and never issues an HTTP
  request**. `discover_jobs` raises `ATSAuthorizationError` (non-retryable),
  which the *source-registry discovery engine* classifies as
  `provider_restriction` and escalates to `failing` source health on the
  first attempt — one observable failure, no retries, no fabricated data.
  (The `ats_discover` worker path has no source-health escalation; it
  logs one failure and continues.)
- `main.py` drops `indeed` from `--boards` before the browser context is
  created and exits with code **2** if no runnable board remains. Mixed
  board lists (e.g. `--boards indeed,linkedin`) continue with the
  remaining boards.
- The seeded source row is `enabled=false`
  (`data/job_sources_seed.json`, priority 950).

**The two Indeed routes are not interchangeable.** The browser board is a
*visible, operator-driven* discovery path that records into the
browser-board tracking table (`applied_jobs_tracking`). The ATS provider is
a *fail-closed boundary* for the registry-driven discovery engine
(`discovered_jobs`) and stays closed because no authorized API exists.

## 2. Evidence: what was checked

Sources (fetched 2026-10-17; `docs.indeed.com` blocks plain fetches with
HTTP 403, so pages were read via a browser user-agent / web archive):

| Source | Finding |
| --- | --- |
| `https://docs.indeed.com/api-guides/` | API catalog contains only employer/partner products: Job Sync (employers publish their own jobs), Indeed Apply (employer-side apply integration), Candidate/Disposition Sync (ATS-side), Sponsored Jobs (advertiser campaign management), Hiring Lab (labor-market data). **No job-seeker job search endpoint.** |
| `https://docs.indeed.com/mcp` | Indeed MCP server is marked **beta** and documented as available to the **Claude Connector only**; the job seeker authenticates with their own Indeed login. It is not a general/public API this application can be provisioned against, and there are no documented endpoints/scopes to implement against. |
| `https://docs.indeed.com/legal-terms/developer-agreement` | Integration requires Indeed's **written approval** before first use; scraping is prohibited; Indeed has sole discretion over access. |
| `https://www.indeed.com/legal` (Terms of Service, accessed 2026-10-17) | Prohibits automated access, including "bots, scrapers, spiders, AI or Agentic AI", without express written permission. Separately: "Use of any automation, scripting, or bots to automate the Indeed Apply process outside of Indeed's official vendors and tooling is prohibited." |
| `https://www.indeed.com/robots.txt` | For `User-agent: *`: `Disallow: /viewjob`, `Disallow: /rc/`, `Disallow: /pagead/` — i.e. the job-view and click-tracking paths the old browser flow used are explicitly disallowed for all agents. |

Historical note: Indeed's public **Job Search (Publisher) API** is
legacy and no longer documented or available for new integrations.
Third-party reports cite retirement between 2020 and 2024, but those
dates cannot be verified from Indeed's current documentation, so they are
recorded here as reported, not authoritative. It cannot be provisioned
and is not implemented here.

## 2b. Additional finding from official docs (2026-10-17)

Indeed's official documentation contains a `jobSearch` GraphQL **example**
posted to `https://apis.indeed.com/graphql`, but access is gated behind an
unprovisioned service named `job-retrieval-service` (the documented example
response is an access-denial error). That service is not listed in the
Partner Console's provisionable services, and pagination, quotas, field set
and retention terms are not publicly documented. Therefore it cannot be
treated as an available interface for this application; the fail-closed
guards remain.

## 2c. Verification limits

- `docs.indeed.com` and `partners.indeed.com` return HTTP 403 to plain
  fetches; pages were read via archived snapshots and search-indexed
  content as of 2026-10-17. ToS and robots.txt were fetched live.
- Quoted ToS/robots.txt lines are recorded as of 2026-10-17 and should be
  re-checked before any re-enable decision.
- No live Indeed job listings, DOM, or endpoints were accessed during this
  verification.

## 3. What deliberately was NOT done

- **No scraping** of Indeed SERPs or job pages (violates ToS and
  robots.txt; the old browser flow is therefore disabled).
- **No reverse-engineering** of private endpoints (e.g. `mosaic` /
  mobile-app APIs).
- **No replay/evasion** of bot-detection or verification challenges.
- **No MCP client implementation**: it is Claude-Connector-only, beta, and
  has no documented provisioning path this app can verify; implementing
  it would mean inventing endpoints and auth.
- **No env-var/CLI override** to bypass the guards. Re-enabling is a code
  change with review, not a toggle.

## 4. Where the boundary lives

| Location | Behavior |
| --- | --- |
| `apps/jobboards/boards/indeed.py` | `INDEED_BLOCKED_MESSAGE`, `APPLY_BLOCKED_MESSAGE`, `IndeedAccessBlocked`, `IndeedSessionBlocked`, `assert_live_indeed_access_authorized()` (discovery guard), `assert_indeed_apply_authorized()` (submission guard). Pure helpers (`parse_search_html`, `card_dict_to_job`, `_parse_card`, `_extract_cards`, `classify_indeed_session`, `extract_indeed_job_detail`, URL/state/salary helpers) remain available **offline**. |
| `apps/discovery/ats/indeed.py` | Registered provider `indeed`: `capabilities = frozenset()`, never issues an HTTP request; `discover_jobs` raises `ATSAuthorizationError(BLOCKED_REASON)`; `normalize_posting` returns `None`. |
| `apps/discovery/ats/types.py` | `ATSAuthorizationError` (retryable=False) — distinct from bad-identifier (`ATSConfigurationError`) and transient errors. |
| `apps/discovery/sources/engine.py` | `_classify_fetch_error` maps `ATSAuthorizationError` → `ErrorClass.PROVIDER_RESTRICTION`; fatal classes escalate to `failing` on the first failure. |
| `main.py` | `_drop_blocked_boards()` removes `indeed` before browser/auth startup unless the browser switch is on; exits 2 with a clear message if nothing runnable remains. `run_discovery_only` stops the board on `IndeedSessionBlocked` / `SourceRateLimited` and reports the state in the summary (`blocked=...`). |
| `data/job_sources_seed.json` | `Indeed (blocked: no authorized job-seeker API, do not enable)` — `enabled: false`, priority 950. Enabling it by hand reaches the fail-closed provider, which fails observably. |

## 5. Tests (offline only)

- `tests/test_ats_indeed.py` — provider registration, zero-capability
  contract, non-retryable `ATSAuthorizationError` with a network stub that
  fails the test if touched, `normalize_posting` returning `None`, engine
  classification `provider_restriction`, immediate `failing` health, and
  isolation (a second source still succeeds).
- `tests/test_indeed_integration.py` — every live board entry point
  raises `IndeedAccessBlocked` before any browser-context access (an
  exploding context stub proves it) when the switch is off, and the
  offline fixture parsing helpers keep working.
- `tests/test_indeed_browser_discovery.py` — the two authorization
  switches, the session classifier, detail extraction and identity
  verification, the enrichment merge, the remote-only gate and the
  browser-profile status helper.
- `tests/test_indeed_discovery_persistence.py` — the discovery-only
  persistence chain: recording, canonical URL/identity, idempotency,
  sparse updates, enriched description persistence, and the
  no-application guarantee.
- `tests/test_board_adapters.py` — Indeed URL building/extraction stays
  covered offline.
- No live Indeed network test exists **by design**; the live evidence is
  recorded in `docs/indeed_browser_run_report.md`.

## 5b. Authorized browser mode (human-supervised discovery only)

As of 2026-10-19 an *opt-in, human-supervised* browser discovery mode
exists for operators who control the browser profile and accept the
platform terms themselves:

- Enable with `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1`.
- Disabled by default; the fail-closed guard (`IndeedAccessBlocked`)
  still raises when it is not set.
- **Submission stays closed.** `IndeedApplyFlow.run` and
  `IndeedBoard.apply_to_job` require `JOBAGENT_INDEED_AUTHORIZED_APPLY=1`
  *in addition to* the browser switch; this repository never sets it.
- The adapter **never types credentials** into a login form. When the
  session is missing it reports the state and continues with the public
  (signed-out) result cards. Use `python main.py --browser-login` to sign
  in manually in the visible profile.
- The ATS discovery provider (`apps/discovery/ats/indeed.py`) is
  unchanged and remains fail-closed (`provider_restriction`).
- `main.py` no longer drops `indeed` from `--boards` when the mode is
  enabled; it prints the enabled state.
- Use `--discover-only` with a small `--limit` to avoid application
  work; results are persisted with status `discovered`.
- `--enrich` additionally opens each listing's detail page (in its own
  tab) and merges only the fields that were actually observed. The
  description is stored in the tracking row (`job_description`).
- The mode does not bypass CAPTCHA, MFA, login checkpoints, or any
  platform restriction. If a Cloudflare "Just a moment" / verification
  page or any other challenge is presented, the source **stops** for
  that run (`IndeedSessionBlocked`, state `checkpoint`); no automated
  bypass, no stealth, no proxy evasion. A HTTP 429 pauses the source
  through the shared `SourceRateLimiter` and stops the run as well.
- The run uses the shared application browser profile (see
  `docs/browser_profile.md`). Chrome 136+ blocks remote debugging against
  the default Chrome profile, so a dedicated profile or profile copy is
  required. The operator's everyday Chrome profile is never used.
- Live evidence (2026-10-19/20): `--boards indeed --discover-only
  --limit 3` with the authorized mode parsed 16 visible cards per page
  and recorded 3 jobs with 0 errors; a run with `--enrich`
  (`disc-297aaeaa9c`) stored 4 174- and 6 331-character descriptions with
  the identity verified against the listing id. Later runs on the same
  profile were stopped by Indeed itself (HTTP 429 / a Cloudflare
  interstitial) and are reported as `blocked=rate_limited` /
  `blocked=checkpoint` — no bypass was attempted. See
  `docs/indeed_browser_run_report.md` for the exact runs, the observed
  challenge/rate-limit events and the database verification.
- Since 2026-10-19 the run prints an **exactly reconcilable card
  accounting** (`[discover-only] CARDS … reconciled=True`): every parsed
  card ends in exactly one named outcome (duplicate in search /
  remote-rejected / below `min_salary` / accepted), and accepted cards
  split into yielded + dropped-by-budget. Live run `disc-aac43e61b0`:
  51 cards parsed, 30 remote-gate rejections, 21 accepted, 8 yielded,
  8 duplicates, 0 errors. Note that `--limit` is applied **per
  (keyword, location) search pair**, not per run.
- The board also records the **route transitions** it performs
  (`[discover-only] ROUTES …`): `https://www.indeed.com/` →
  `https://in.indeed.com/?r=us` (country redirect), `/jobs?q=…&l=…`
  (+ Indeed's own `vjk` visitor token) → `/viewjob?jk=<id>`.
- The **application surface** of a listing can be inspected read-only
  (`scripts/inspect_indeed_surface.py`,
  `apps/jobboards/boards/indeed_surface.py`): 1 of 4 inspected listings
  offered Indeed's native apply (`directApply=true`, target
  `smartapply.indeed.com`), 3 routed to the employer's own site
  (`directApply=false`). **No listing page renders an application
  question** — the question surface is behind the apply control, which
  this repository does not enter. The gap is recorded explicitly
  (`question_coverage: "not_observed"`). See
  `docs/indeed_readiness_report.md`.

### Failure classification

| Situation | Code | Behaviour |
| --- | --- | --- |
| Switch off | — | `IndeedAccessBlocked` before any browser access |
| Cloudflare / verification page | `CODE=ACCESS_BLOCKED` | `IndeedSessionBlocked(state="checkpoint")`; the source stops for the run |
| HTTP 429 | `CODE=RATE_LIMITED` | `SourceRateLimited`; the source is paused and the run stops |
| Results page never renders cards | `CODE=SEARCH_TIMEOUT` / `CODE=SEARCH_INTERSTITIAL` | counted as an empty result set, retried within the bounded policy |
| Detail page of a different posting | `CODE=DETAIL_IDENTITY_MISMATCH` | the card stays un-enriched; nothing is merged |

## 6. Re-enable checklist (all required)

1. Obtain **written authorization from Indeed** (partner agreement /
   written approval) or access to an interface Indeed explicitly
   provisions for this application, including its documented quotas,
   pagination and data-use terms.
2. Implement a real client honoring that documentation **only** — no
   scraping, no guessed endpoints, no challenge bypass.
3. Keep the fail-closed guards until the client is reviewed against the
   authorization's terms; replace the guards and the blocked provider in
   the same reviewed change.
4. Add live-contract tests for the authorized interface and update this
   document with the authorization reference (date, contact, agreement).

Until then, `indeed` remains unavailable through the **discovery engine**
(`discovered_jobs` / ATS provider) and through **automated application
submission**. It is reachable only through the operator-enabled
**browser discovery** route described in §5b, which records into the
browser-board tracking table and never submits anything.
