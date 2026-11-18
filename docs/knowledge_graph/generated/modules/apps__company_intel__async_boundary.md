---
kind: source-module
source_path: apps/company_intel/async_boundary.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: d47fdc817cf71852ca596552b23bac4bec7753c0fdcece78b7cf15780c5bb320
---

# apps/company_intel/async_boundary.py

> Async-boundary helpers for company intelligence. JobAgent is synchronous, but the browser-backed source adapter uses Playwright's *sync* façade, which marks the calling thread with a running event loop in thread-local storage (Playwright calls ``asyncio._set_running_loop`` on its own loop after every call; see ``playwright._impl._sync_base``). Django's ``async_unsafe`` guard (``django.utils.async…

Generated structural note. Source file is authoritative: `apps/company_intel/async_boundary.py` (sha256 `d47fdc817cf71852…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/async_boundary.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3101 bytes |
| Source sha256 | `d47fdc817cf71852ca596552b23bac4bec7753c0fdcece78b7cf15780c5bb320` |

## Entry points

- `thread_has_loop_marker` (public_function, line 40)
- `run_orm_safely` (public_function, line 54)

## Classes

- None.

## Functions

- `thread_has_loop_marker()` (line 40) — True when this thread carries a running-loop marker. Both a real asyncio context (``loop.is_running()``) and a thread marked by Playwright's sync façade (loop set in TLS but parked in a greenlet) rep…
- `run_orm_safely(func: Callable[[], T])` (line 54) — Run a self-contained unit of ORM work. Normally executes directly in the current thread with zero overhead. When the current thread carries a loop marker, the unit runs in a dedicated worker thread i…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `static_import`
- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

