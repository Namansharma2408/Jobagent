# Centralized Job-Source Registry + Source-Driven Discovery Engine

Discovery is source-driven, not one large crawler: explicitly registered
sources are fanned out to provider implementations, normalized into the
existing job model, deduplicated, filtered/scored, and persisted into the
existing SQLite pipeline. The application side is untouched.

```text
                    SEARCH REQUEST (SearchRequest)
                              |
                              v
                      DiscoveryEngine
                              |
                              v
                    Source Registry (JobSource rows: WHAT exists)
                              |
              +----------------+----------------+
              |                |                |
              v                v                v
         greenhouse         lever            ashby   (future: workday, ...)
     Provider Registry (Python implementations: HOW to fetch)
              |                |                |
              +----------------+----------------+
                              |
                              v
                    NormalizedJob (EXISTING model)
                              |
                              v
               dedup (provider + provider_job_id) -> filter/score
                              |
                              v
                    SQLite (DiscoveredJob) -> QUEUED
                              |
                              v
                  EXISTING APPLICATION SYSTEM
```

## 1. What the Source Registry is

The control plane for discovery: it answers *what sources exist, what
type they are, which provider handles them, what identifier is required,
how they are accessed, whether they are enabled, how aggressively they
may be queried, and what health they are in*. Implemented as the
`JobSource` model (`job_sources` table) plus helpers in
`apps/discovery/sources/registry.py`. It contains **metadata only, never
scraping logic**.

## 2. What a Source is

One `JobSource` row = one discoverable source: a Greenhouse company board
(`source_type=ats_company`, `provider=greenhouse`, `identifier=<token>`)
or a future global feed (`source_type=job_board`, `provider=arbeitnow`,
`identifier=""`). Fields: name, source_type, provider, identifier,
careers_url, region, countries, language, discovery_method,
requires_api_key, requires_login, application_url_available, enabled,
priority, concurrency_limit, requests_per_minute, timeout_seconds,
capabilities (source-level override), last_success_at, last_failure_at,
consecutive_failures, health_status, source_metadata, timestamps.
Unique on `(provider, identifier)`. Per-source rate fields are optional
overrides; when NULL the provider policy in `config/automation.yaml`
applies (no duplication). Manageable via Django admin or
`python manage.py source_registry add|list|enable|disable|update|health`.

## 3. What a Provider is

A Python class implementing `ATSProvider.discover_jobs(company,
identifier)` + `normalize_posting(...)` over plain HTTP (see
`docs/ats_discovery.md`): `GreenhouseProvider`, `LeverProvider`,
`AshbyProvider`. Providers fetch + normalize; they know nothing about
sources, search, or SQLite.

## 4. Source Registry vs Provider Registry

- **Source registry** = configuration/data (`JobSource` rows): WHAT.
- **Provider registry** = code (`ATSProviderRegistry`,
  `get_ats_registry()`, `@register_ats_provider("name")`): HOW.
  The engine maps `source.provider -> provider implementation` with no
  if/elif chains, so adding Workday later is implement + test +
  register, with zero engine changes.

## 5. How SearchRequest works

`SearchRequest(query, locations, countries, remote, employment_types,
departments, keywords, max_results)` in
`apps/discovery/sources/search.py` is provider-agnostic: no provider
must support every field. Server-side filtering does not exist on these
ATS APIs (bulk listings), so the engine applies the search post-hoc via
`matches_search()` on normalized jobs. **Missing data never excludes**
— only positive mismatches drop a job. `max_results` caps persisted
writes per run to bound load.

## 6. How Discovery Engine works

`DiscoveryEngine.execute(search)` (`apps/discovery/sources/engine.py`):
load enabled sources -> `select_sources()` (enabled, not-disabled
health, known provider, country overlap, priority order) -> per source:
adapt to `(company, identifier)`, `provider.discover_jobs(...)`,
post-hoc search match, `upsert_job()` (existing dedup), provenance,
filter/score -> update source health -> per-provider `ATSMetrics`.
Sequential by design (per-provider token buckets already bound the
rate; deterministic SQLite writes). One source failing is logged,
counted, health-recorded, and discovery continues with the next
source/provider. `dry_run=True` (CLI default) fetches + matches but
writes nothing and touches no health state.

## 7. How jobs move into SQLite

Reuses `apps/discovery/ats/worker.py` primitives: identity
`(provider, external_job_id)`, fallback `(provider, canonical_url)`,
never title; re-runs refresh descriptive fields + `last_seen_at` and
preserve `first_seen_at`; statuses outside
`{DISCOVERED, FILTERED, QUEUED}` (SUBMITTED, UNKNOWN_SUBMISSION_STATE,
...) keep status + score, so discovery never resets applied jobs.
Provenance rows (`DiscoveryRun` with `provider="engine"`,
`JobDiscoverySource`, `JobSnapshot`) match the existing pipeline, and
the ready state is `QUEUED` (no `READY_TO_APPLY` literal exists —
claimed by `apps/discovery/queue.py` into `apps/applications/worker.py`).

## 8. How rate limiting works

Per-provider token buckets from `config/automation.yaml`
(greenhouse/lever/ashby: 10 req/min, burst 3) via the existing
`PacingController`; retries reuse `compute_backoff_ms` with Retry-After
precedence; HTTP 429 sleeps the provider signal; 4xx never retries and
never trips breakers; per-provider circuit breakers stop calls during
sustained outages. Throttling slows one source, never the engine.

## 9. How to add a new company

```bash
python manage.py source_registry add --name Acme --provider greenhouse --identifier acme
python manage.py source_registry add --name "Acme EU" --provider lever --identifier acme-eu \
  --countries Germany,Netherlands --region Europe
python manage.py source_registry list
```

## 10. How to add a new provider

1. Implement `class XProvider(ATSProvider)` (fetch with `get_json` or
   `fetch_with_retry`, skip malformed postings, return `NormalizedJob`,
   set `capabilities`).
2. Decorate with `@register_ats_provider("x")`.
3. Import it once (engine/registry modules import built-ins for
   side-effect registration).
4. Add fixtures + `tests/test_x.py` (mocked HTTP).
5. Add an `x:` policy to `config/automation.yaml`.
6. Register sources with `provider=x` — engine, selection, dedup, CLI,
   and docs need no changes.

## 11. How provider health is tracked

Per-source `last_success_at / last_failure_at / consecutive_failures /
health_status` (`healthy / degraded / failing / disabled`). Success
resets failures (strained runs with retries/429s mark `degraded`);
failure increments (`1-2 → degraded`, `≥3 → failing`); `disabled` rows
are never selected and never touched. Inspect with
`python manage.py source_registry health`.

## 12. How application remains separated

The engine writes only discovery-stage fields and only moves jobs within
`{DISCOVERED, FILTERED, QUEUED}`. FormScanner, knowledge/question
ontology, answer generation, the application state machine (including
`UNKNOWN_SUBMISSION_STATE`), idempotency, retry/backoff, circuit
breakers, submission persistence, and the authenticated browser profile
are untouched; no code in `apps/applications/` or `apps/browser/` was
modified, and ATS discovery launches no browser.

## Seed + commands

```bash
python manage.py source_registry seed                       # data/job_sources_seed.json (3 greenhouse, 1 lever, 1 ashby, 1 arbeitnow-disabled, 1 indeed-disabled)
python manage.py source_registry discover --query "software engineer" --countries Germany --remote        # dry-run
python manage.py source_registry discover --query "engineer" --write --max-results 50 --limit-sources 5  # persist
```

ATS-provider details (endpoints, pagination, limitations) live in
`docs/ats_discovery.md`.
