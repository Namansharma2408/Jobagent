---
kind: source-module
source_path: apps/outreach/discovery/errors.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: b0a55d9d6ec6eaf9bfdb0ca6bdd7bea9ab45614918745d220d9642cebd353542
---

# apps/outreach/discovery/errors.py

> Error classification and the retry policy of the discovery worker. Every failure is classified into exactly one category so that the worker can decide, without guessing, whether a failure is worth retrying: =========================== ========== ================================ category retryable typical cause =========================== ========== ================================ ``network_timeo…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/errors.py` (sha256 `b0a55d9d6ec6eaf9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/errors.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7704 bytes |
| Source sha256 | `b0a55d9d6ec6eaf9bfdb0ca6bdd7bea9ab45614918745d220d9642cebd353542` |

## Entry points

- `ClassifiedError` (public_class, line 79) — via `dataclass`
- `DiscoveryError` (public_class, line 98)
- `SelectorError` (public_class, line 104)
- `VerificationRequiredError` (public_class, line 110)
- `SearchQuotaError` (public_class, line 116)
- `AuthenticationExpiredError` (public_class, line 122)
- `AccessRestrictedError` (public_class, line 128)
- `classify_error` (public_function, line 139)
- `BackoffPolicy` (public_class, line 198) — via `dataclass`
- `should_retry` (public_function, line 217)
- `sleep_seconds` (public_function, line 226)

## Classes

- `ClassifiedError` (line 79) — A failure with its category and its retry decision.
  - methods: `to_dict`
- `DiscoveryError` (line 98) — inherits Exception — Base class of the discovery worker's own errors.
- `SelectorError` (line 104) — inherits DiscoveryError — The page layout did not contain what the parser expects.
- `VerificationRequiredError` (line 110) — inherits DiscoveryError — A challenge / verification must be resolved by a human.
- `SearchQuotaError` (line 116) — inherits DiscoveryError — The account reached the platform's search limit.
- `AuthenticationExpiredError` (line 122) — inherits DiscoveryError — The stored session is no longer authenticated.
- `AccessRestrictedError` (line 128) — inherits DiscoveryError — The source refused automated access.
  - methods: `__init__`
- `BackoffPolicy` (line 198) — Bounded exponential backoff with jitter.
  - methods: `delay_for`

## Functions

- `classify_error(exc: BaseException, *, source: str='')` (line 139) — Classify an exception into one of :data:`ERROR_CATEGORIES`.
- `should_retry(error: ClassifiedError, attempt: int, *, max_attempts: int)` (line 217) — Whether another attempt is allowed for this failure.
- `sleep_seconds(seconds: float)` (line 226) — Indirection so tests never really sleep.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

