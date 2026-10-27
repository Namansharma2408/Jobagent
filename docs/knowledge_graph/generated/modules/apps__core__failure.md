---
kind: source-module
source_path: apps/core/failure.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: 0bca11919753c006fd5c0a6a29758bb1993dfa7f4fcdc86817c76f3e8994254f
---

# apps/core/failure.py

Generated structural note. Source file is authoritative: `apps/core/failure.py` (sha256 `0bca11919753c006…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/failure.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18758 bytes |
| Source sha256 | `0bca11919753c006fd5c0a6a29758bb1993dfa7f4fcdc86817c76f3e8994254f` |

## Entry points

- `FailureClass` (public_class, line 11)
- `FailureReason` (public_class, line 21)
- `FailureInfo` (public_class, line 70) — via `dataclass`
- `classify_failure` (public_function, line 137)
- `RetryPolicy` (public_class, line 295)
- `CircuitBreaker` (public_class, line 334)
- `get_browser_circuit_breaker` (public_function, line 416)
- `get_llm_circuit_breaker` (public_function, line 427)
- `get_knowledge_circuit_breaker` (public_function, line 438)
- `execute_with_retry` (public_function, line 449)
- `is_browser_failure` (public_function, line 502)
- `is_session_failure` (public_function, line 524)
- `is_submission_uncertain` (public_function, line 543)

## Classes

- `FailureClass` (line 11) — inherits str, Enum — Classification of failure types for retry policy.
- `FailureReason` (line 21) — inherits str, Enum — Specific failure reasons for classification.
- `FailureInfo` (line 70) — Structured failure information.
- `RetryPolicy` (line 295) — Bounded retry policy with exponential backoff.
  - methods: `__init__`, `calculate_backoff`, `should_retry`
- `CircuitBreaker` (line 334) — Circuit breaker for preventing cascading failures.
  - methods: `__init__`, `state`, `record_success`, `record_failure`, `can_execute`, `get_status`, `reset`

## Functions

- `classify_failure(exc: Exception | None=None, reason: FailureReason | None=None, message: str='', context: dict[str, Any] | None=None)` (line 137) — Classify a failure and return structured info.
- `_infer_reason(exc: Exception | None, message: str)` (line 171) — Infer failure reason from exception and message.
- `_classify_reason(reason: FailureReason)` (line 256) — Map reason to failure class.
- `_get_max_retries(failure_class: FailureClass)` (line 277) — Get max retries for failure class.
- `_get_initial_backoff(failure_class: FailureClass)` (line 286) — Get initial backoff in ms for failure class.
- `get_browser_circuit_breaker()` (line 416)
- `get_llm_circuit_breaker()` (line 427)
- `get_knowledge_circuit_breaker()` (line 438)
- `execute_with_retry(operation: Callable[[], Any], failure_info: FailureInfo, retry_policy: Optional[RetryPolicy]=None, on_retry: Optional[Callable[[int, FailureInfo], None]]=None)` (line 449) — Execute operation with retry policy.
- `is_browser_failure(exc: Exception)` (line 502) — Check if exception indicates browser failure.
- `is_session_failure(exc: Exception)` (line 524) — Check if exception indicates session/auth failure.
- `is_submission_uncertain(exc: Exception, page_url: str='')` (line 543) — Check if failure indicates submission uncertainty.

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`

## Dependents

- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `static_import`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `static_import`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`

## Related tests

- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `test_reference`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `test_reference`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

