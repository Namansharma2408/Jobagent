# LinkedIn Jobs Discovery Integration

How the `linkedin` board discovers, records, enriches, and (optionally)
claims LinkedIn Jobs listings end-to-end. This doc covers the Jobs-page
discovery path (`https://www.linkedin.com/jobs/`); outreach and ATS
discovery live elsewhere (`outreach_docs/`, `ats_discovery.md`).

## 1. Discovery entry point

`LinkedInBoard.ensure_jobs_page()` opens the Jobs home page, NOT the
feed, before any search runs. The current page is classified by
`_classify_jobs_session()`:

| State | Trigger | Behavior |
| --- | --- | --- |
| `AUTHENTICATED` | `linkedin.com/jobs` in URL | Proceed with search |
| `AUTHWALL` | `/authwall` redirect (pacing: authentication_challenge) | Stop: raise `LinkedInProtectionError` |
| `LOGIN_REQUIRED` | `/login`, `/uas/` redirects, "please log in" text | Fall back to existing `login()` flow |
| `CHECKPOINT` | `/checkpoint`, `/challenge/`, captcha, identity-verification, account-restriction text | Stop: raise `LinkedInProtectionError` |
| `RATE_LIMITED` | HTTP 429 / rate-limit text | Stop: raise `LinkedInProtectionError` |
| `UNKNOWN` | Anything else | Fall back to `login()`, re-classify; recovery is attempted before failing |

`LinkedInProtectionError` stops the whole run: detection only, never a
bypass. Sessions live in the persistent browser profile
(`data/browser_profile/`), so a manual checkpoint resolution in that
profile is remembered by later runs.

## 2. DOM extraction (current obfuscated card model)

The Jobs page builds search cards with obfuscated CSS classes (`i0l*`)
and no stable element attributes: there is **no** `data-job-id` and no
`/jobs/view/` anchors on the search page. Cards are anchored through
`/jobs/search-results/?currentJobId=<id>` links instead.

`apps/jobboards/search.py` therefore:

- Scans all anchors matching currentJobId links (`_extract_job_links`,
  `_parse_search_link`) — never channel/page attributes.
- Splits doubled card text: the visible title row of each card contains
  TWO title lines on one anchor (one visible, one hidden/collapsed in
  fixtures via block-level span styling); `_split_doubled_card_text`
  separates them. A cleaner logo/text ("CloudNine logo") is stripped
  from company names.
- Reads `Easy Apply` vs external/Promoted status and posted age from
  the FULL anchor text, computed BEFORE the doubling split strips the
  meta row.
- Deduplicates at stream level: the first parse per `currentJobId`
  wins (page chrome, e.g. "Show all jobs…" CTAs, embeds earlier
  cards' IDs).

## 3. Discovery-only mode

```
python main.py --discover-only              # record with status=discovered
python main.py --discover-only --enrich     # also fetch descriptions
python main.py --boards linkedin --discover-only --limit 5 --headless
```

`--discover-only` is structurally incapable of submitting:

- `--auto-submit` is rejected (CLI check in `parse_args`).
- `dry_run=True` and `auto_submit=False` are hard-coded into the
  board context.
- `apply_to_job` is never called and no queue claim is taken.
- `max_discoveries` is set by `--limit`; `--limit 0` falls back to the
  configured `max_jobs_to_discover` budget.

Each record goes into `applied_jobs_tracking` with
`status = 'discovered'`, `application_type = board name`,
`application_url` = the listing URL, and `search_keyword` =
the originating query. A second discovery run records nothing
(`ever_seen` dedup) and instead reports `duplicates`.

### Detail-page enrichment (`--enrich`)

With `--enrich`, after every discovered card the stream navigates to
the listing's detail page and extracts:

- full description text (cleaned to a bounded length),
- posted-age text ("X days ago"),
- applicant count ("N applicants") where LinkedIn exposes it,
- company/location back-filled from the detail header when the card
  itself carried only the title (today's title-only anchor variant).

Enrichment is failure-isolated: any exception (element renamed, page
state change, timeout) degrades to `enriched=False`, defaults stay
empty (`""` / `False`), and the listing is recorded anyway. Enrichment
never invents a field it cannot read, and never raises.

Observable diagnostics (stdout):

- `[search] CODE=DETAIL_NAV_FAILED` — detail page did not open.
- `[search] CODE=DETAIL_PROTECTION` — a protection signal was hit on
  the detail page; the card is recorded un-enriched.
- `[search] CODE=DETAIL_NO_DESCRIPTION` — no description rendered
  (variant layout); the card is still recorded.
- `[search] enriched job <id>: description_chars=...` — success.

Enrichment never claims or applies anything.

## 4. Rate limiting and error handling

LinkedIn discovery streams always carry a `SourceRateLimiter`
(`apps/jobboards/rate_limit.py`) from the board adapter:

- `ensure_available()` pauses between listings, honors backoff
  deadlines, and 429 responses feed `record_response()` so the
  limiter adapts (run under `JOBAGENT_ALLOW_SUBMIT=0`-safe paths as
  well).
- Any pacing/config error surfaces as `SourceRateLimited`, stopping
  the discovery loop for that board without killing sibling boards
  in a multi-board discovery run (each board's summary is isolated).

`RemoteOnly` gating: `--discover-only` honors the same
`remote_only`/`check_job_remote` gates as the application pipeline —
rejected rows are recorded with `status='rejected_non_remote'` and a
note, which is terminal and never re-queued by later runs.

## 5. Claiming discovered jobs (two-phase workflow)

A normal application run skips anything ever seen
(`already_processed(..., only_unseen=True)` — "discovered" counts as
seen). A run started with `--allow-retry` re-attempts them
(`already_processed(..., only_unseen=False)`) because "discovered" is
NOT in `already_processed`'s terminal-status list — its only commit
point was via the "discovered" status, and nothing was ever submitted
for it. `bool(getattr(job, 'enriched', False))` and the record itself
are the durable markers used to distinguish "seen but never attempted"
from real failures.

The full safety invariants still apply (see COMMANDS.md): a claim
creates a `queued` row atomically, idempotently, and the same
per-run `--auto-submit`/HITL ledger of the normal apply pipeline.

## 6. Current scope vs. the lifecycle model

This integration currently persists itself in
`applied_jobs_tracking`, not in `DiscoveredJob` of the
`docs/job_lifecycle.md` engine (which is used by the generic
discovery-engine providers). This keeps the Jobs-page discovery
self-contained in the `linkedin` board path today. The lifecycle
state machine (see `docs/job_lifecycle.md`) recognizes the same
states; extending the `linkedin_jobs` integration to `DiscoveredJob`
requires only a provider adapter, not a UX change. Conversely it is
safe today: `run_discovery_only` and the claim path operate on the
same `AppliedJobsLogger` data plane as the normal application flow.

## 7. Verification

- `tests/test_linkedin_dom_fixtures.py` — production extraction
  functions against a sanitized DOM snapshot (`jobs.html`, October
  2026), including doubled-text recovery, multi-card parsing, edge
  cards (blank title, no location, duplicate IDs).
- `tests/test_linkedin_discovery_integration.py` — extraction →
  `run_discovery_only` → tracking DB → later claim chain against the
  same fixture, fully offline (see `docs/testing.md`).
- `tests/test_enrich_contract.py` — enrichment contract (navigation
  failure, protection signal, empty extraction, description merge,
  title-only company/location back-fill).

Live checkpoints (`--discover-only --limit 5 --enrich`) exercise the
authwall/checkpoint path and are to be run manually under the
operator's LinkedIn profile; they print classifications and never
submit.
