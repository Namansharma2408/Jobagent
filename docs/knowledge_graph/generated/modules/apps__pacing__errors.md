---
kind: source-module
source_path: apps/pacing/errors.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 99d1af03764c877cc7a5df45b83ae9df10871017ae3614417a94422784965ffa
---

# apps/pacing/errors.py

> Error classification and retry policy decisions.

Generated structural note. Source file is authoritative: `apps/pacing/errors.py` (sha256 `99d1af03764c877c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/errors.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3059 bytes |
| Source sha256 | `99d1af03764c877cc7a5df45b83ae9df10871017ae3614417a94422784965ffa` |

## Entry points

- `ErrorClass` (public_class, line 8)
- `RetryDecision` (public_class, line 21)
- `classify_error` (public_function, line 45)
- `retry_decision` (public_function, line 70)
- `is_retryable` (public_function, line 74)

## Classes

- `ErrorClass` (line 8) — inherits str, Enum
- `RetryDecision` (line 21) — inherits str, Enum

## Functions

- `classify_error(exc: BaseException | None=None, *, reason: str='')` (line 45)
- `retry_decision(error_class: ErrorClass)` (line 70)
- `is_retryable(error_class: ErrorClass)` (line 74)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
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

