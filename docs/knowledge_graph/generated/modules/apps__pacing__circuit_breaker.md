---
kind: source-module
source_path: apps/pacing/circuit_breaker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 022d6344e65f547dfd5038584b2cebc373333eb003169edcdd3001b2b856729c
---

# apps/pacing/circuit_breaker.py

> Per-provider circuit breaker. CLOSED -> OPEN after ``failure_threshold`` consecutive failures. OPEN -> HALF_OPEN after ``cooldown_ms``. HALF_OPEN -> CLOSED on success, -> OPEN on failure.

Generated structural note. Source file is authoritative: `apps/pacing/circuit_breaker.py` (sha256 `022d6344e65f547d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/circuit_breaker.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3608 bytes |
| Source sha256 | `022d6344e65f547dfd5038584b2cebc373333eb003169edcdd3001b2b856729c` |

## Entry points

- `CircuitState` (public_class, line 18)
- `CircuitOpenError` (public_class, line 24)
- `CircuitBreaker` (public_class, line 33)
- `get_circuit_breaker` (public_function, line 117)

## Classes

- `CircuitState` (line 18) — inherits str, Enum
- `CircuitOpenError` (line 24) — inherits RuntimeError
  - methods: `__init__`
- `CircuitBreaker` (line 33)
  - methods: `__init__`, `state`, `_maybe_half_open`, `allow_request`, `check`, `record_success`, `record_failure`, `_open`, `reset`

## Functions

- `get_circuit_breaker(name: str, config: CircuitBreakerConfig | None=None)` (line 117)

## Imports (first-party)

- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]] — evidence: `static_import`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `static_import`
- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `static_import`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_opencode_provider|tests/test_opencode_provider.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `test_reference`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `test_reference`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `test_reference`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_opencode_provider|tests/test_opencode_provider.py]] — evidence: `test_reference`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

