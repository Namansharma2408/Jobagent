# ATS-First Job Discovery

Browser-less discovery for Greenhouse, Lever, and Ashby using each
provider's **official public job-posting interface** over plain HTTP.
No Playwright, no authentication, no evasion — only published postings.

| Provider   | Endpoint (GET, no auth)                                              | Identifier                     |
|------------|----------------------------------------------------------------------|--------------------------------|
| greenhouse | `https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` | board token (`acme`)           |
| lever      | `https://api.lever.co/v0/postings/{site}?mode=json` (+ EU fallback)  | site name (`acme`)             |
| ashby      | `https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true` | board name (`acme`) |

Verified against current official docs: Greenhouse Job Board API
(`developers.greenhouse.io/job-board.html`), Lever Postings API
(`github.com/Lever/postings-api`), Ashby public Job Posting API.
Do NOT use the authenticated Harvest API for discovery.

## Architecture

```text
ATSCompany (DB rows or verified-boards dataset)
        ↓
ATSProviderRegistry.get("greenhouse" | "lever" | "ashby")
        ↓
provider.discover_jobs(company, identifier)   # plain HTTP, no browser
        ↓
NormalizedJob (EXISTING apps.discovery.providers.base model)
        ↓
upsert into DiscoveredJob  (dedup: provider+external_job_id, else provider+canonical_url)
        ↓
evaluate_filters → score_job → DISCOVERED / FILTERED / QUEUED
        ↓
application worker claims QUEUED (unchanged)
```

**Ready state note:** the codebase has no `READY_TO_APPLY` literal.
The discovery-ready state is `QUEUED` (`ApplicationState.QUEUED`),
claimed by `apps/discovery/queue.py` → processed by
`apps/applications/worker.py`. ATS discovery follows the same contract.

## Files

Created:

- `apps/discovery/ats/__init__.py`, `types.py` — `ATSCompany`,
  `ATSMetrics`, `ATSError` hierarchy (`ATSConfigurationError`
  non-retryable vs `ATSTransientError`/`ATSRateLimited` retryable).
- `apps/discovery/ats/http.py` — shared `requests` helper (timeout 20s,
  error classification, malformed-JSON handling).
- `apps/discovery/ats/base.py` — `ATSProvider` ABC + `fetch_with_retry`
  (token bucket + circuit breaker + backoff with Retry-After precedence)
  + `ATSProviderRegistry` / `register_ats_provider`.
- `apps/discovery/ats/registry.py` — re-export import path.
- `apps/discovery/ats/greenhouse.py`, `lever.py`, `ashby.py`.
- `apps/discovery/ats/companies.py` — DB + dataset company loaders.
- `apps/discovery/ats/worker.py` — `run_ats_discovery()` + `upsert_job()`.
- `apps/discovery/management/commands/ats_discover.py` — CLI.
- `apps/discovery/migrations/0002_atscompany.py` — new table only.
- `tests/test_ats_greenhouse.py`, `test_ats_lever.py`,
  `tests/test_ats_ashby.py`, `tests/test_ats_registry.py`,
  `tests/test_ats_worker.py`.
- `docs/ats_discovery.md` (this file).

Modified (small, additive):

- `apps/discovery/providers/base.py` — optional ATS fields on the
  existing `NormalizedJob` (department, team, workplace_type, job_level,
  job_url, published_at, updated_at, board_token). No existing call site
  changes.
- `apps/discovery/models.py` + `admin.py` — new `ATSCompany` model only.
- `config/automation.yaml` — added `ashby` provider policy (10 rpm,
  burst 3, matching greenhouse/lever).

Untouched: `FormScanner`, knowledge system, submission state machine,
`apps/applications/worker.py`, pacing controller/backoff/circuit-breaker/
idempotency implementations, browser manager/profiles, existing board
adapters.

## Company configuration

Admin-editable `ATSCompany` rows (`ats_companies` table): name,
`ats_provider`, `ats_identifier`, `careers_url`, `enabled`,
`last_discovered_at`. Unique on `(ats_provider, ats_identifier)`.

No rows yet? Seed from the verified dataset without re-declaring boards:

```bash
python manage.py ats_discover run --from-dataset --limit 5   # dry-run
python manage.py ats_discover run --from-dataset --write      # persist
```

## Rate limiting & retries

Per-provider buckets from `config/automation.yaml` (greenhouse/lever/
ashby: 10 req/min, burst 3) via the existing `PacingController`
token buckets — no global limit, no bursts. Retries (default 3) reuse
`compute_backoff_ms` (exponential + jitter) with **Retry-After
precedence**; HTTP 429 sleeps the provider signal. HTTP 4xx (bad board
identifier) never retries and never trips the circuit breaker; timeouts,
connection errors, HTTP 5xx and 429 retry; per-provider circuit breakers
stop calls during sustained outages. One company's failure is logged and
discovery continues with the next company/provider.

## SQLite behavior

- Identity: `(provider, external_job_id)`; fallback
  `(provider, canonical_url)` when no provider ID. Title never used.
- Re-runs update the existing row (descriptive fields, `last_seen_at`,
  merged `source_metadata` with `discovery_source`, `provider_job_id`,
  board token, timestamp) and preserve `first_seen_at`.
- Statuses outside `{DISCOVERED, FILTERED, QUEUED}` (SUBMITTED,
  SUBMITTING, FAILED, UNKNOWN_SUBMISSION_STATE, REQUIRES_HUMAN, BLOCKED,
  …) keep status + score — discovery never resets applied jobs.
- Provenance: `DiscoveryRun` (provider=`ats`), `JobDiscoverySource`,
  `JobSnapshot` rows, same as the existing pipeline.

## Manual testing

```bash
python manage.py ats_discover test greenhouse <board-token>
python manage.py ats_discover test lever <site-name>
python manage.py ats_discover test ashby <board-name>
python manage.py ats_discover run --limit 5              # dry-run DB companies
python manage.py ats_discover run --from-dataset --write # persist dataset boards
```

`test` never writes and never applies. `run` writes only with `--write`.

## Provider limitations

- **Greenhouse:** list endpoint has no salary unless the board exposes
  `pay_input_ranges` (detail-only); `employment_type` not exposed on
  list. One response, no pagination.
- **Lever:** `skip`/`limit` pagination (100/page, 50-page cap).
  EU-hosted sites: automatic one-time fallback to `api.eu.lever.co`.
  `published_at` only when the posting carries `createdAt`.
- **Ashby:** unlisted jobs (`isListed: false`, direct-link only) are
  skipped in bulk discovery. Compensation shapes vary; parsing tries
  `summaryComponents` → `compensationTiers` → nested `components` and
  takes the `Salary` entry; anything else yields `None` salaries.

## Adding a new provider (e.g. Workable)

1. Implement `class WorkableProvider(ATSProvider)` in
   `apps/discovery/ats/workable.py` (fetch with `get_json` or
   `fetch_with_retry`, skip malformed postings, return `NormalizedJob`).
2. Decorate with `@register_ats_provider("workable")`.
3. Import it in `apps/discovery/ats/worker.py` (one line).
4. Add fixtures + `tests/test_ats_workable.py` (mocked HTTP).
5. Add a `workable:` policy to `config/automation.yaml`.

The worker, registry, dedup, and CLI need no changes.
