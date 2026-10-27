---
kind: source-module
source_path: apps/pacing/token_bucket.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: a6da9605a02482403397de414b1123a3792efccb3c6f42faf9cf16e8e5860a63
---

# apps/pacing/token_bucket.py

> Token bucket rate limiter. Limits are configuration-driven; nothing here assumes a provider threshold. The bucket smooths worker bursts — it is not an evasion mechanism.

Generated structural note. Source file is authoritative: `apps/pacing/token_bucket.py` (sha256 `a6da9605a0248240…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/token_bucket.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3940 bytes |
| Source sha256 | `a6da9605a02482403397de414b1123a3792efccb3c6f42faf9cf16e8e5860a63` |

## Entry points

- `TokenBucket` (public_class, line 16)
- `SyncTokenBucket` (public_class, line 80)

## Classes

- `TokenBucket` (line 16) — Classic token bucket with async acquisition.
  - methods: `__init__`, `_refill`, `_async_sleep`, `acquire`, `try_acquire`
- `SyncTokenBucket` (line 80) — Thread-safe synchronous variant for the non-async workers.
  - methods: `__init__`, `_refill`, `acquire`, `try_acquire`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`

## Related tests

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

