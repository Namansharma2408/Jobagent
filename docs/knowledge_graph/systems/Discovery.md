---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Discovery

Finding jobs, normalising them, deduplicating them and putting them in a
queue. Discovery never applies to anything.

## Two independent paths

| | Path A — source-driven ATS | Path B — browser boards |
| --- | --- | --- |
| Entry points | `manage.py discovery_run`, `job_pipeline`, `source_registry discover`, `ats_discover` | `main.py --boards`, `--discover-only`, `--career-pages`, `--monitor` |
| Transport | Plain HTTP | Playwright / Chrome |
| Orchestrator | `apps/discovery/sources/engine.py:DiscoveryEngine` | `apps/jobboards/search.py:stream_jobs` + per-board `stream_jobs` |
| Provider contract | `apps/discovery/ats/base.py:ATSProvider` | `apps/jobboards/boards/base.py:JobBoard` |
| Normalized record | `apps/discovery/providers/base.py:NormalizedJob` | `apps/jobboards/search.py:JobCard` |
| Persistence | `discovered_jobs` (Django ORM) | `applied_jobs_tracking` (standalone SQLite) |
| Browser used | no | yes |
| Pacing | per-provider token bucket + circuit breaker | `SourceRateLimiter` (persistent per-source backoff) |

They are **not** unified — see [[docs/knowledge_graph/decisions/ADR-0002]] and
[[docs/knowledge_graph/KNOWN_ISSUES]] #K8.

## Path A — source-driven ATS discovery

### Modules

| Module | Role |
| --- | --- |
| `apps/discovery/sources/registry.py` | `JobSource` CRUD + deterministic `select_sources()` |
| `apps/discovery/sources/engine.py` | `DiscoveryEngine.execute()` — the orchestrator |
| `apps/discovery/sources/search.py` | `SearchRequest`, `matches_search()` |
| `apps/discovery/sources/capabilities.py` | Capability vocabulary and lookup |
| `apps/discovery/ats/base.py` | `ATSProvider`, `ATSProviderRegistry`, `register_ats_provider` |
| `apps/discovery/ats/{greenhouse,lever,ashby,indeed}.py` | Provider implementations |
| `apps/discovery/ats/http.py` | `ats_session()`, `DEFAULT_TIMEOUT_S` |
| `apps/discovery/ats/types.py` | `ATSError` hierarchy, `ATSMetrics` |
| `apps/discovery/ats/worker.py` | `upsert_job()` and the persistence primitives |
| `apps/discovery/providers/base.py` | `NormalizedJob`, `RawJob`, `JobCandidate`, `DiscoveryProvider` |
| `apps/discovery/identity.py` | `canonicalize_url`, `job_identity`, `content_hash`, `job_content_hash` |
| `apps/discovery/filtering.py` | `evaluate_filters` — hard filters |
| `apps/discovery/scoring.py` | `score_job` — deterministic scoring |
| `apps/discovery/queue.py` | Claim/release/lease operations on `DiscoveredJob` |
| `apps/discovery/planner.py` | `build_search_plan(config)` — which provider gets which queries |
| `apps/discovery/service.py` | `run_discovery()` — search → fetch → normalize → dedup → filter → score → persist |

### Selection

Hard filters (exclude): `enabled = False`, `health_status = disabled`,
provider not in the provider registry, country mismatch (only when both
sides declare countries). Ordering: `priority` ascending, then `name`.

`degraded` and `failing` do **not** exclude a source — a struggling
source must not hide healthy ones, and skipping it forever would prevent
recovery detection.

### Matching

`matches_search(job, search)` is applied **post-hoc** to the normalised
job, because the ATS APIs are bulk-listing interfaces with no
server-side search. Missing data never excludes a job; only positive
mismatches do.

### Deduplication

Identity is `(provider, external_job_id)` with a canonical-URL fallback.
`job_content_hash()` hashes only the mutable discovery fields, so an
unchanged posting produces **no write** — it is recorded as unchanged
rather than updated.

### Scoring

`score_job(job, keywords, threshold=75.0)` is deterministic and needs no
LLM:

| Component | Max |
| --- | --- |
| `title_match` | 25 |
| `skills` | 25 |
| `remote` | 15 |
| `salary` | 15 |
| `employment_type` | 10 |
| `description_quality` | 10 |

### Backpressure

When `queue_depth() >= settings.max_queued`, discovery keeps running and
persisting, but passing jobs are held at `DISCOVERED` instead of growing
the application queue without bound.

## Path B — browser board discovery

### Modules

| Module | Role |
| --- | --- |
| `apps/jobboards/search.py` | `JobCard`, `KeywordScheduler`, LinkedIn search URL building, card/detail extraction, `stream_jobs` |
| `apps/jobboards/boards/base.py` | `JobBoard` contract, `BoardContext`, `register_board`, `get_board` |
| `apps/jobboards/boards/{linkedin_board,glassdoor,wellfound,naukri,indeed,ats_board}.py` | Per-site adapters |
| `apps/jobboards/career_pages.py` | `CareerPageAgent` — Greenhouse/Lever/Ashby/Workday/generic career boards |
| `apps/jobboards/page_monitor.py` | `PageMonitor` — daily scan and diff |
| `apps/jobboards/page_store.py` | `PagesStore` — page registry + seen-job snapshot (SQLite) |
| `apps/jobboards/rate_limit.py` | `SourceRateLimiter` — persistent per-source backoff |
| `apps/jobboards/remote_filter.py` | The remote-only policy |
| `apps/jobboards/daily_runner.py` | One-shot daily monitor run |
| `apps/jobboards/api.py` | Board and page REST views |

### Keyword scheduling

`KeywordScheduler` selects the next keyword by avoiding immediate
repetition and preferring keywords that have not recently produced
unique jobs. It persists its state.

### The remote-only gate

`check_job_remote(...)` raises `RemoteOnlyRejection` when remote-only
mode is enabled and the job is not verifiably remote. Region
eligibility requires explicit work-authorisation facts — a bare "Remote"
label is not enough.

## Which source should I change?

| If you are changing… | Read |
| --- | --- |
| Which sources exist / are enabled / their health | [[docs/knowledge_graph/SOURCE_REGISTRY]] |
| How a provider fetches postings | `apps/discovery/ats/` and [[docs/knowledge_graph/sources/ATS-Providers]] |
| How the engine selects, matches, scores, persists | `apps/discovery/sources/engine.py` and [[docs/knowledge_graph/EXECUTION_FLOWS]] Flow 1 |
| How LinkedIn discovery works | [[docs/knowledge_graph/sources/LinkedIn]] |
| Job identity and dedup rules | [[docs/knowledge_graph/DATA_MODEL]] |
| The queue and its claim leases | `apps/discovery/queue.py` and [[docs/knowledge_graph/DATA_MODEL]] |

## Related

- [[docs/knowledge_graph/DATA_MODEL]] — the two persistence pathways in detail.
- [[docs/knowledge_graph/FAILURE_MODES]] — how a failing source is isolated.
- [[docs/knowledge_graph/systems/Pacing-and-Retries]] — the token buckets the providers use.
- `docs/source_registry.md`, `docs/ats_discovery.md`.
