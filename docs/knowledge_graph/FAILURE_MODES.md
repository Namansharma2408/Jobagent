---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Failure modes

How the system fails, how each failure is classified, and what the
system does about it.

## Failure classification

`apps/core/failure.py` is the shared classifier.

### `FailureClass`

| Class | Meaning |
| --- | --- |
| `transient` | Retry with backoff |
| `permanent` | Do not retry — a configuration or data problem |
| `security_blocked` | A protection mechanism was detected; a human must intervene |
| `data_related` | The applicant's data or the page data is wrong |
| `infrastructure` | A browser/LLM/knowledge-store failure |
| `unknown` | Unclassified — treated conservatively |

### `FailureReason`

| Group | Reasons |
| --- | --- |
| Transient | `network_interruption`, `temporary_navigation_timeout`, `browser_disconnect`, `temporary_llm_connection_issue`, `page_load_timeout`, `locator_timeout`, `dom_mutation` |
| Permanent | `invalid_required_answer`, `ambiguous_submit`, `knowledge_corruption` |
| Security-blocked | `captcha`, `mfa`, `checkpoint` |
| Data-related | `missing_profile_field`, `invalid_select_option`, `file_not_found` |
| Infrastructure | `browser_process_exited`, `browser_context_closed`, `page_closed`, `llm_service_unavailable`, `knowledge_store_read_failure`, `knowledge_store_write_failure` |
| Session/auth | `session_expired`, `auth_required` |
| Submission uncertainty | `submission_uncertain` |
| Stuck | `stuck_operation` |
| Unknown | `unclassified` |

`classify_failure(exc, reason, message, context)` returns a
`FailureInfo`. `RetryPolicy.calculate_backoff()` and `should_retry()` turn
that into bounded retries.

### ATS-specific classification

`apps/discovery/ats/types.py` splits provider errors more sharply, because
the right response differs:

| Exception | Retryable | Trips the circuit breaker | Meaning |
| --- | --- | --- | --- |
| `ATSConfigurationError` | no | no | Wrong board token / bad payload shape — a caller error |
| `ATSAuthorizationError` | no | no | The source is not authorized to be queried at all. Classified as `PROVIDER_RESTRICTION` (fatal): one attempt, immediate `failing` health, no retry loop |
| `ATSTransientError` | yes | yes | Timeout, connection error, HTTP 5xx |
| `ATSRateLimited` | yes | yes | HTTP 429 — honour `retry_after` before retrying |

## The ATS provider retry loop

`apps/discovery/ats/base.py:fetch_with_retry`:

```
for attempt in range(max_attempts):
    check circuit breaker
    wait for a per-provider token bucket slot
    try:
        result = fn()
    except ATSTransientError:
        record failure, count 429, back off (Retry-After wins), retry
    except ATSConfigurationError:
        record failure, re-raise immediately
    except Exception:
        record failure, re-raise
    record success
    return result
```

`max_attempts` comes from the provider policy in `config/automation.yaml`
(`retry.maxAttempts`, default 3). Backoff precedence:
provider `Retry-After` > provider config > local exponential default
(`apps/pacing/backoff.py`).

## Circuit breakers

`apps/pacing/circuit_breaker.py`:

```
CLOSED  --(failure_threshold consecutive failures)-->  OPEN
OPEN    --(cooldown_ms elapsed)-->                      HALF_OPEN
HALF_OPEN --(success)-->   CLOSED
HALF_OPEN --(failure)-->   OPEN
```

`get_circuit_breaker(name)` returns one breaker per provider. The ATS
base class calls `check()` before every request, `record_success()` after
one, and `record_failure()` on a transient error.

`apps/core/failure.py` also provides a second, separate set of breakers
(`get_browser_circuit_breaker()`, `get_llm_circuit_breaker()`,
`get_knowledge_circuit_breaker()`) for non-provider resources.

## Source-level failure isolation

The engine never lets one source break a run.

| Situation | Behaviour |
| --- | --- |
| Unknown provider for a source | Source is **skipped** with a reason; not counted as a failure |
| `ATSConfigurationError` | Counted as a failure, source health updated, run continues |
| `ATSTransientError` after all retries | Counted as a failure, source health updated, run continues |
| `ATSAuthorizationError` | One attempt, immediate `failing` health, run continues |
| Provider returns a malformed posting | The provider skips that posting; the rest of the board is still processed |

Health states: `healthy` → `degraded` (1-2 consecutive failures) →
`failing` (≥3) → `disabled` (operator action).

`degraded` and `failing` sources are **still selected** so recovery can
be observed.

## Browser and page failures

| Failure | Detection | Response |
| --- | --- | --- |
| Security challenge / CAPTCHA | `apps/browser/detector.is_security_challenge` (checks real challenge content, not just URL markers) | Stop the run; the operator resolves it manually in the browser profile |
| Auth wall | `apps/applications/application_method.classify_auth_state(url)` → `AUTH_REQUIRED` | Job moves to `REQUIRES_HUMAN` / `AUTH_REQUIRED` |
| Checkpoint | `classify_auth_state` → `CHECKPOINT` | Run stops; never bypassed |
| Session expired | `apps/core/failure.is_session_failure` | Re-auth is required; the operator signs in manually |
| Browser context closed / process exited | `is_browser_failure` | Infrastructure failure class; bounded retry |
| Navigation timeout | `FailureReason.TEMPORARY_NAVIGATION_TIMEOUT` | Transient — retry with backoff |
| Locator timeout | `FailureReason.LOCATOR_TIMEOUT` | Transient — retry with backoff |
| DOM mutation | `FailureReason.DOM_MUTATION` | Transient — retry with backoff |
| 429 from a board | `apps/jobboards/rate_limit.py` records the response; `Retry-After` feeds the backoff | Source is blocked during the backoff window |
| 429 from an ATS provider | `ATSRateLimited` | Backoff honours `retry_after` |

## Form failures

| Failure | Response |
| --- | --- |
| Unresolved required field | Recorded as `needs_review`; harvested by `apps/applications/harvest.py` |
| Invalid answer for the field type | `apps/forms/validator.validate_answer` rejects it; the field stays unresolved |
| Answer contradicts the profile | `apps/knowledge/resolution/ollama_v2._check_profile_contradiction` rejects the candidate |
| Answer contradicts stored knowledge | `_check_knowledge_contradiction` rejects the candidate |
| Upload not confirmed | `apps/forms/upload_status.classify_upload` maps evidence to `FILE_SELECTED` / `PENDING` / `CONFIRMED` / `REJECTED` / `UNVERIFIED`. A file input returning without an exception is only `FILE_SELECTED` |
| Missing file | `upload_status.check_document` pre-checks existence, readability, extension and size |

## Submission failures — the important ones

| Situation | Recorded state | Resubmitted? |
| --- | --- | --- |
| Submit control not found | `NEEDS_REVIEW` / `UNKNOWN_SUBMISSION_STATE` | No |
| Click raised | `UNKNOWN_SUBMISSION_STATE`, `submission_unknown=True` | No |
| Click succeeded but no confirmation observed | `UNKNOWN_SUBMISSION_STATE`, `submission_unknown=True` | No |
| Confirmation observed | `SUBMITTED`, `IdempotencyStore.mark_submitted` | Never again |
| Provider reported success but unverified | Downgraded to `UNKNOWN_SUBMISSION_STATE` | No |
| `ApplicationUnknownOutcome` raised | `UNKNOWN_SUBMISSION_STATE` | No |
| Process crashed mid-submission | The scheduler demotes `RUNNING` to `UNKNOWN` at startup (`apps/pacing/scheduler.recover_interrupted`) so the state is verified externally before any resume | Not automatically |

## Idempotency and stuck-claim recovery

- `IdempotencyStore.already_submitted(provider, job_id, applicant_id)` is
  checked before any provider work.
- `apps/discovery/queue.recover_expired_claims(now)` returns expired
  `PREPARING` jobs to `QUEUED` — except jobs whose submission state is
  unknown.
- `apps/pacing/scheduler.recover_interrupted()` demotes stale `RUNNING`
  entries to `UNKNOWN`.
- `release(job_id, status, claimed_by=...)` only applies if that worker
  still holds the claim, so a stale worker can never release a job that
  another worker has since claimed.

## Queue and resource health

`apps/core/queue_health.QueueHealthTracker` counts
queued / started / completed / failed / skipped / needs_review /
submission_uncertain / security_challenge / auth_required, and exposes
`is_starved()` and `detect_stuck_items()`.

`apps/core/resource_monitor.ResourceMonitor` tracks open pages and
contexts, records snapshots and computes a trend so a page/context leak
is visible before it degrades a long run.

## Observability of failures

`apps/observability/codes.py` defines the canonical `ErrorCode` taxonomy.
Failures should log `CODE=<NAME>` so a run can be aggregated with:

```bash
rg --no-ignore -o 'CODE=[A-Z_]+' logs/ | sort | uniq -c | sort -rn
```

**Note:** the live code imports `ErrorCode` from
`apps.observability.events`, not from `apps.observability.codes` — the
two modules have drifted. See [[docs/knowledge_graph/KNOWN_ISSUES]] #K4.
