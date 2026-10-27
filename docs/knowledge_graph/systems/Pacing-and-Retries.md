---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Pacing and retries

The infrastructure that keeps JobAgent from going too fast, retrying the
wrong things, or double-submitting.

## Modules

| Module | Role |
| --- | --- |
| `apps/pacing/config.py` | Loads `config/automation.yaml` + environment overrides; `get_automation_config()` |
| `apps/pacing/controller.py` | `PacingController` — the single place where meaningful waits happen |
| `apps/pacing/token_bucket.py` | The token bucket primitive |
| `apps/pacing/circuit_breaker.py` | Per-provider CLOSED → OPEN → HALF_OPEN breaker |
| `apps/pacing/backoff.py` | Exponential backoff with Retry-After precedence |
| `apps/pacing/idempotency.py` | `IdempotencyStore` — never submit the same application twice |
| `apps/pacing/scheduler.py` | `ApplicationScheduler` — a persistent scheduler that survives restarts |
| `apps/pacing/state_machine.py` | `ApplicationState` + the explicit transition table |
| `apps/pacing/errors.py` | Pacing-specific errors |
| `apps/pacing/metrics.py` | Pacing metrics counters |
| `apps/pacing/linkedin.py` | LinkedIn-specific protection detection |
| `apps/pacing/form_engine.py` | Pacing hooks used by the form engine |
| `apps/pacing/handoff.py` | Handoff between stages |
| `apps/pacing/providers/base.py` | Provider policy base |
| `apps/core/failure.py` | The shared failure classifier and `RetryPolicy` |
| `apps/jobboards/rate_limit.py` | `SourceRateLimiter` — persistent per-source browser backoff |

## Configuration

`config/automation.yaml` is the single source of pacing values.
`AUTOMATION_CONFIG_PATH` overrides the file location; environment
variables overlay individual values. **No business logic may hardcode
these values** — import `get_automation_config()` instead.

```yaml
automation:
  maxConcurrentApplications: 1
application_queue:
  min_start_interval_ms: 5000
pacing:
  filters:          { min_ms: 2000, max_ms: 5000 }
  jobDetails:       { min_ms: 3000, max_ms: 8000 }
  applicationStart: { min_ms: 15000, max_ms: 30000 }
  formTransition:   { min_ms: 1000, max_ms: 3000 }
  uploadCompletion: { min_ms: 1000, max_ms: 2000 }
  postSubmit:       { min_ms: 2000, max_ms: 5000 }
retry:
  maxAttempts: 3
  baseBackoffMs: 30000
  maxBackoffMs: 1800000
  jitterMs: 5000
circuitBreaker:
  failureThreshold: 3
  cooldownMs: 300000
  halfOpenRequests: 1
```

Each provider also has a policy:

```yaml
providers:
  linkedin:
    requestsPerMinute: 4
    burst: 1
    maxConcurrentSubmissions: 1
    autonomousSubmissionAllowed: false
    pacingMultiplier: 2.0
  greenhouse: { requestsPerMinute: 10, burst: 3, ... }
  ...
```

`autonomousSubmissionAllowed` is **false** for `linkedin` and
`wellfound`, **true** for `greenhouse`, `lever`, `ashby`, `workday` and
`google_forms`.

Note that `workday` has a policy but no provider implementation — see
[[docs/knowledge_graph/KNOWN_ISSUES]] #K6.

## The controller

`apps/pacing/controller.py:PacingController`:

- `provider_bucket(name)` — a per-provider token bucket.
- `delay_range_for(stage)` — the configured delay range for a stage.
- `pick_delay_ms(stage)` — a jittered pick inside that range. Jitter
  exists **only** to avoid synchronised worker bursts, never to evade a
  provider's protections.
- `wait(stage, ...)` — the bounded wait.
- `acquire(...)` — takes a concurrency/submission slot and returns a
  `ReleaseHandle` (a context manager).
- `record_success()` / `record_rate_limit()` — feed the limiter.
- `enforce_min_start_interval()` — the `application_queue.min_start_interval_ms`
  floor between application starts.

`get_pacing_controller()` is the singleton accessor;
`set_pacing_controller()` is the test hook.

## Backoff precedence

`apps/pacing/backoff.py`:

```
provider Retry-After  >  provider config  >  local exponential default
```

`compute_backoff_ms(attempt, config, retry_after=...)` returns the delay
in milliseconds; `parse_retry_after(value)` parses a `Retry-After` header
in either seconds or HTTP-date form.

## Circuit breakers

`apps/pacing/circuit_breaker.py`, one breaker per provider name:

```
CLOSED  --(failure_threshold consecutive failures)-->  OPEN
OPEN    --(cooldown_ms elapsed)-->                      HALF_OPEN
HALF_OPEN --(success)-->   CLOSED
HALF_OPEN --(failure)-->   OPEN
```

`CircuitOpenError` is raised by `check()`. The ATS base class calls
`check()` before each request.

`apps/core/failure.py` has a second, independent set of breakers:
`get_browser_circuit_breaker()`, `get_llm_circuit_breaker()`,
`get_knowledge_circuit_breaker()`.

## Idempotency

`apps/pacing/idempotency.py`:

```python
build_idempotency_key(provider, job_id, applicant_id)
```

`IdempotencyStore` persists rows in `application_submissions`:

| Method | Purpose |
| --- | --- |
| `already_submitted(provider, job_id, applicant_id)` | Checked **before** any provider work |
| `record_submission_started(...)` | Before the attempt |
| `mark_submitted(...)` | Only after a verified confirmation |
| `mark_unknown(...)` | When the outcome could not be verified |
| `get_status(...)` | Diagnostics |
| `duplicate_prevention_count()` | Reporting |

## The persistent scheduler

`apps/pacing/scheduler.py:ApplicationScheduler` survives process
restarts.

- `enqueue` / `enqueue_if_absent` — add work.
- `due(...)` — work whose time has come.
- `recover_interrupted()` — `RUNNING` entries discovered at startup are
  demoted to `UNKNOWN`, so submission state is verified externally before
  any resume decision.
- `schedule_retry(...)` / `block(...)` — retry and quarantine paths.

## The state machine

`apps/pacing/state_machine.py` defines `ApplicationState` and an
explicit `_TRANSITIONS` table. Terminal states: `SUBMITTED`, `BLOCKED`,
`DUPLICATE`. `UNKNOWN_SUBMISSION_STATE` has no edge back to `QUEUED` —
that is the mechanism that prevents automatic resubmission of an
unverifiable submission.

`apps/core/constants.py:ApplicationStatus` is a **different, unused**
vocabulary — see [[docs/knowledge_graph/KNOWN_ISSUES]] #K3.

## The browser-side limiter

`apps/jobboards/rate_limit.py:SourceRateLimiter` is separate from the
controller because it must survive a process restart:

- `before_request()` / `ensure_available()` — block the source during a
  backoff window.
- `record_response(status, retry_after)` — persist the counters and the
  backoff.
- `stats()` — diagnostics.

`SourceRateLimited` is the exception raised when a source is blocked.

## Related

- [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S6, #S11, #S13.
- [[docs/knowledge_graph/FAILURE_MODES]] — the failure tables.
- [[docs/knowledge_graph/systems/Persistence]] — the stores these subsystems own.
