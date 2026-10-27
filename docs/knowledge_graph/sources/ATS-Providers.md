---
kind: source
generated: false
status: maintained
evidence_type: verified_from_source
---

# Sources — Generic ATS providers

The HTTP-only providers for Greenhouse, Lever and Ashby, plus the
career-page agent that drives the same boards in a browser.

## Why a separate ATS path exists

The three ATS platforms expose **public, bulk-listing JSON APIs**. No
browser is needed, no login is needed, and the data is stable. That
makes them the reliable backbone of discovery — and it keeps them
completely separate from the browser path.

The same platforms also appear in the *browser* path, via
`apps/jobboards/career_pages.py:CareerPageAgent`, which opens the
company's board page and applies. The two paths are independent.

## The provider contract

`apps/discovery/ats/base.py:ATSProvider`:

```python
class ATSProvider(ABC):
    name: str = "base"
    capabilities: frozenset[str] = frozenset()

    @abstractmethod
    def discover_jobs(self, company: str, identifier: str) -> list[NormalizedJob]: ...
    @abstractmethod
    def normalize_posting(self, posting: dict, *, company: str, identifier: str) -> NormalizedJob | None: ...
```

Rules:

- A provider **must never raise for a single malformed posting** — skip
  it and keep going.
- It may raise `ATSError` for board-level failures (invalid identifier,
  transport, rate-limit exhaustion).
- `capabilities` declares what the normalised output can supply. The
  vocabulary includes `keyword_search`, `location_filter`,
  `remote_filter`, `employment_type_filter`, `department_filter`,
  `compensation`, `published_at`, `application_url`.
- Providers never claim server-side search they do not have — all three
  current ATS APIs are bulk-listing interfaces filtered client-side by
  the engine.

The base class owns the shared transport behaviour: the per-provider token
bucket, the circuit breaker, `fetch_with_retry` (which retries **only**
`ATSTransientError`, honours `Retry-After`, and never retries
`ATSConfigurationError`), and a `metrics_snapshot`.

## Registered providers

| Provider | Module | Registry decorator | Status |
| --- | --- | --- | --- |
| Greenhouse | `apps/discovery/ats/greenhouse.py` | `@register_ats_provider("greenhouse")` | Enabled |
| Lever | `apps/discovery/ats/lever.py` | `@register_ats_provider("lever")` | Enabled |
| Ashby | `apps/discovery/ats/ashby.py` | `@register_ats_provider("ashby")` | Enabled |
| Indeed | `apps/discovery/ats/indeed.py` | `@register_ats_provider("indeed")` | Registered but **fail-closed** — see [[docs/knowledge_graph/sources/Indeed]] |
| Workday | — | — | **Not implemented.** `config/automation.yaml` has a `workday:` policy but no provider — see [[docs/knowledge_graph/KNOWN_ISSUES]] #K6 |
| Arbeitnow | — | — | **Not implemented.** A disabled seed row exists — see [[docs/knowledge_graph/KNOWN_ISSUES]] #K7 |

The built-ins are imported for their side-effect registration in
`apps/discovery/sources/registry.py`.

## The registry

`apps/discovery/ats/base.py:ATSProviderRegistry` — a name → factory
map. `get_ats_registry()` returns the singleton;
`register_ats_provider(name)` is the decorator.
`apps/discovery/ats/registry.py` is a backwards-compatible re-export.

There are **no `if/elif` chains** at the call sites: the engine maps
`source.provider` to a provider implementation through the registry.
Adding a provider is implement → test → register, with zero engine
changes.

## Normalization

Providers normalise into the **existing** `NormalizedJob` model
(`apps/discovery/providers/base.py`) — there is deliberately no second job
schema.

`apps/discovery/identity.py` then supplies:

- `canonicalize_url(url)` — drops tracking parameters, lowercases scheme
  and host, strips a trailing `/`, sorts the query, drops the fragment.
- `job_identity(provider, external_job_id, canonical_url)` —
  `sha256(f"{provider}:{external_job_id or canonical_url}")[:32]`.
- `job_content_hash(normalized)` — sha256 over the mutable discovery
  fields only, so an unchanged posting produces no write.

## HTTP layer

`apps/discovery/ats/http.py` — `ats_session()` builds the requests
session; `DEFAULT_TIMEOUT_S` is the default timeout.

## The worker

`apps/discovery/ats/worker.py` holds the persistence primitives the
engine reuses: `upsert_job()`, identity resolution, field refresh,
`last_seen_at` updates that preserve `first_seen_at`, and the rule that
statuses outside `{DISCOVERED, FILTERED, QUEUED}` (e.g. `SUBMITTED`,
`UNKNOWN_SUBMISSION_STATE`) keep their status and score — **discovery
never resets an applied job**.

## Career pages (the browser twin)

`apps/jobboards/career_pages.py:CareerPageAgent` supports Greenhouse,
Lever, Ashby, Workday and a generic keyword-driven board:

- `detect_platform(page)` — identifies which platform a page is.
- `extract_jobs_for_url(...)` with `_entries_greenhouse`,
  `_entries_lever`, `_entries_ashby`, `_entries_workday`,
  `_entries_generic`.
- `apply_to_job(...)` with `_apply_greenhouse`, `_apply_lever`,
  `_apply_ashby`, `_apply_generic`.
- Field filling: `_fill_named_fields`, `_fill_by_id_keywords`,
  `_fill_labelled_fields`.
- `_attach_resume`, `_submit_form`, `_check_confirmation`.

`apps/jobboards/boards/ats_board.py:ATSBoard` is the board adapter that
bridges the two worlds: it discovers over HTTP
(`apps/jobboards/boards/ats.py:stream_ats_jobs`) and applies through the
`DeterministicApplicationAgent`.

`apps/jobboards/boards/ats.py` also holds the dataset-driven board
loader: `load_verified_boards(dataset_path, enabled_providers, min_board_jobs)`
and the per-platform fetchers `fetch_greenhouse_jobs`,
`fetch_lever_jobs`, `fetch_ashby_jobs`, `fetch_workable_jobs`.

## Rate limiting

Per-provider token buckets from `config/automation.yaml`
(`greenhouse`/`lever`/`ashby`: 10 requests/minute, burst 3) via
`apps.pacing.controller.PacingController`. Retries reuse
`compute_backoff_ms` with Retry-After precedence; a 429 sleeps for the
provider's signal; 4xx never retries and never trips a breaker;
per-provider circuit breakers stop calls during a sustained outage.
Throttling slows one source, never the engine.

## Tests

| Test | Focus |
| --- | --- |
| `tests/test_ats_greenhouse.py` | Greenhouse provider (mocked HTTP) |
| `tests/test_ats_lever.py` | Lever provider (mocked HTTP) |
| `tests/test_ats_ashby.py` | Ashby provider (mocked HTTP) |
| `tests/test_ats_indeed.py` | The Indeed fail-closed boundary |
| `tests/test_ats_registry.py` | The provider registry |
| `tests/test_ats_worker.py` | `upsert_job` and persistence (integration) |
| `tests/test_career_pages.py` | The career-page agent |
| `tests/test_source_registry.py` | The source registry |

## Verification status

| Claim | Status |
| --- | --- |
| The providers exist, are registered and implement the contract | `verified_from_source` |
| The normalisation and identity rules | `verified_from_source` + `verified_by_test` |
| The provider behaviour against the real APIs | `verified_by_test` only — the tests use **mocked HTTP**. **Not live-verified** in this vault |
| The career-page browser behaviour | `verified_by_test`; live runs are not recorded in this vault |

**Do not describe these providers as live-verified.** They pass
fixture-based tests; no live HTTP verification is recorded here.

## Existing documentation

`docs/ats_discovery.md` — the ATS endpoints, pagination and limitations.
`docs/source_registry.md` — the registry write-up (see
[[docs/knowledge_graph/KNOWN_ISSUES]] #K11 for what has drifted).

## Related

- [[docs/knowledge_graph/systems/Discovery]] — Path A in full.
- [[docs/knowledge_graph/SOURCE_REGISTRY]] — the registry view.
- [[docs/knowledge_graph/systems/Pacing-and-Retries]] — the token buckets.
