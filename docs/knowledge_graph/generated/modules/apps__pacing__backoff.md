---
kind: source-module
source_path: apps/pacing/backoff.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: cfb4ca7378d3b19e93c78db10279a63b5b8ffd57556d6d0278a085f31732605b
---

# apps/pacing/backoff.py

> Exponential backoff with Retry-After precedence. Provider signals outrank local defaults: provider Retry-After > provider config > local exponential default Jitter is used only to avoid synchronized worker bursts, not to evade provider protections.

Generated structural note. Source file is authoritative: `apps/pacing/backoff.py` (sha256 `cfb4ca7378d3b19e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/backoff.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2171 bytes |
| Source sha256 | `cfb4ca7378d3b19e93c78db10279a63b5b8ffd57556d6d0278a085f31732605b` |

## Entry points

- `compute_backoff_ms` (public_function, line 21)
- `parse_retry_after` (public_function, line 43)
- `backoff_seconds_for_attempt` (public_function, line 72)

## Classes

- None.

## Functions

- `compute_backoff_ms(attempt: int, config: RetryConfig | None=None, *, retry_after: str | float | None=None, now: float | None=None, rand: Callable[[float], float]=random.uniform)` (line 21) — Delay before the next attempt, in milliseconds.
- `parse_retry_after(value: str | float | int | None, *, now: float | None=None)` (line 43) — Parse a Retry-After header value (seconds or HTTP-date).
- `backoff_seconds_for_attempt(attempt: int, config: RetryConfig | None=None, *, retry_after: str | float | None=None)` (line 72)

## Imports (first-party)

- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]] — evidence: `static_import`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `static_import`
- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `test_reference`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

