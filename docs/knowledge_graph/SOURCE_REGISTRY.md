---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Source registry

JobAgent has **two registries** that are easy to confuse, plus a third
implicit one for browser boards.

| Registry | Kind | Key | Question it answers | Module |
| --- | --- | --- | --- | --- |
| Source registry | Data (`JobSource` rows, table `job_sources`) | `(provider, identifier)` | *What* sources exist, are they enabled, how healthy are they | `apps/discovery/models.py`, `apps/discovery/sources/registry.py` |
| Provider registry | Code | provider name | *How* do I fetch that source's jobs | `apps/discovery/ats/base.py` |
| Board registry | Code | board name | *How* do I drive this site's browser flow | `apps/jobboards/boards/base.py` |

The source registry contains **metadata only** — never scraping logic.
The provider registry contains **code only** — it knows nothing about
sources, search or the database.

## Per-source notes

| Source | Notes | Last verification evidence |
| --- | --- | --- |
| Greenhouse (ATS) | [[docs/knowledge_graph/sources/ATS-Providers]] | `tests/test_ats_greenhouse.py` (mocked HTTP) — **not live-verified** in this vault |
| Lever (ATS) | [[docs/knowledge_graph/sources/ATS-Providers]] | `tests/test_ats_lever.py` (mocked HTTP) — **not live-verified** |
| Ashby (ATS) | [[docs/knowledge_graph/sources/ATS-Providers]] | `tests/test_ats_ashby.py` (mocked HTTP) — **not live-verified** |
| LinkedIn (browser board) | [[docs/knowledge_graph/sources/LinkedIn]] | `tests/test_linkedin_board.py`, `tests/test_linkedin_discovery.py`, `tests/test_linkedin_dom_fixtures.py`, `tests/test_linkedin_discovery_integration.py`; live run reports in `docs/linkedin_jobs_integration_report.md` |
| Glassdoor (browser board) | [[docs/knowledge_graph/systems/Applications]] | `tests/test_board_adapters.py` |
| Wellfound (browser board) | [[docs/knowledge_graph/systems/Applications]] | `tests/test_wellfound_*.py`; live scripts under `scripts/wellfound_*` |
| Naukri (browser board) | [[docs/knowledge_graph/systems/Applications]] | `tests/test_board_adapters.py` |
| Indeed (browser board) | [[docs/knowledge_graph/sources/Indeed]] | `tests/test_indeed_integration.py` — disabled by default |
| Indeed (ATS provider) | [[docs/knowledge_graph/sources/Indeed]] | `tests/test_ats_indeed.py` — fail-closed, no network |
| Career pages (generic ATS boards) | [[docs/knowledge_graph/systems/Applications]] | `tests/test_career_pages.py` |
| Google Forms (external application) | [[docs/knowledge_graph/systems/Applications]] | `tests/test_external_applications.py` |
| Arbeitnow (future global board) | — | Seeded **disabled** in `data/job_sources_seed.json`; no provider implementation exists |

## Source selection rules

`select_sources()` in `apps/discovery/sources/registry.py`:

**Hard filters (exclude)**

- `enabled = False`
- `health_status = disabled`
- the provider is not in the provider registry (nothing could run it)
- country mismatch — but only when **both** the search and the source
  declare countries; a source with an empty `countries` list is treated
  as global.

**Ordering**

- `priority` ascending (lower first), then `name` for stability.

**What does *not* exclude a source**

`degraded` and `failing` health states do **not** exclude a source. A
struggling source must never hide healthy ones, and skipping it forever
would prevent recovery detection. The engine tries it, isolates the
failure and records the outcome.

## Enabling, disabling and health

- `enable_source(id)` / `disable_source(id)` flip `enabled` and, for
  disable, set `health_status = disabled`.
- Health transitions (`_record_source_success` / `_record_source_failure`):
  success resets `consecutive_failures`; failure increments
  (`1-2 → degraded`, `≥3 → failing`). A strained run (retries or 429s)
  marks the source `degraded` even though it succeeded.
- Inspect with `python manage.py source_registry health`.

## Adding a source

```bash
python manage.py source_registry add --name Acme --provider greenhouse --identifier acme
python manage.py source_registry add --name "Acme EU" --provider lever --identifier acme-eu \
  --countries Germany,Netherlands --region Europe
python manage.py source_registry list
```

Seeded sources come from `data/job_sources_seed.json`
(`python manage.py source_registry seed`): three Greenhouse boards, one
Lever, one Ashby, one disabled Arbeitnow row and one disabled Indeed row.

## Adding a provider

1. Implement `class XProvider(ATSProvider)` — `discover_jobs()` and
   `normalize_posting()`. Skip malformed postings instead of raising.
   Set `capabilities`.
2. Decorate with `@register_ats_provider("x")`.
3. Import the module once for the side-effect registration (the built-ins
   are imported by `apps/discovery/sources/registry.py`).
4. Add fixtures and `tests/test_x.py` with mocked HTTP.
5. Add an `x:` policy to `config/automation.yaml`.
6. Register sources with `provider=x`.

The engine, selection, dedup, CLI and the docs need no changes.

## Rate limiting per source

Per-provider token buckets come from `config/automation.yaml`
(`greenhouse`/`lever`/`ashby`: 10 requests/minute, burst 3) via
`apps.pacing.controller.PacingController`. Retries reuse
`compute_backoff_ms` with Retry-After precedence; a 429 sleeps for the
provider's signal; 4xx never retries and never trips a breaker;
per-provider circuit breakers stop calls during a sustained outage.
Throttling slows one source, never the engine.

The browser boards have a separate, persistent per-source limiter
(`apps/jobboards/rate_limit.py`, table `source_rate_limits`) that records
request and 429 counters and blocks requests during a backoff window.

## Existing documentation

`docs/source_registry.md` is the original, longer write-up of the source
registry and the discovery engine. It was written against an earlier
revision; the parts that still match the code are restated here, and the
differences are recorded in [[docs/knowledge_graph/KNOWN_ISSUES]]. `docs/ats_discovery.md`
covers the ATS endpoints, pagination and limitations.
