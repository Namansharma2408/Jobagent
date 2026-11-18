---
kind: source-module
source_path: apps/pacing/controller.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: af4e0c19fbf6f5e3c0b4f6600a4460ce5bbbf33b7970688820270266aad73a02
---

# apps/pacing/controller.py

> Centralized pacing controller — the single place where meaningful waits happen. All business workers request pacing through here. Fixed delays come from configuration ranges (see config/automation.yaml); jitter exists only to avoid synchronized worker bursts.

Generated structural note. Source file is authoritative: `apps/pacing/controller.py` (sha256 `af4e0c19fbf6f5e3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/controller.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8276 bytes |
| Source sha256 | `af4e0c19fbf6f5e3c0b4f6600a4460ce5bbbf33b7970688820270266aad73a02` |

## Entry points

- `PacingAction` (public_class, line 22)
- `WaitOptions` (public_class, line 54) — via `dataclass`
- `ReleaseHandle` (public_class, line 60)
- `PacingController` (public_class, line 80)
- `get_pacing_controller` (public_function, line 239)
- `set_pacing_controller` (public_function, line 247)

## Classes

- `PacingAction` (line 22) — inherits str, Enum
- `WaitOptions` (line 54)
- `ReleaseHandle` (line 60) — Concurrency/submission slot handle.
  - methods: `__init__`, `release`, `__enter__`, `__exit__`
- `PacingController` (line 80) — Provider-aware pacing + provider rate limiters + global caps.
  - methods: `__init__`, `_bucket`, `provider_bucket`, `delay_range_for`, `pick_delay_ms`, `wait`, `acquire`, `record_success`, `record_rate_limit`, `reset`, `enforce_min_start_interval`

## Functions

- `get_pacing_controller()` (line 239)
- `set_pacing_controller(controller: PacingController | None)` (line 247)

## Imports (first-party)

- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `static_import`
- [[apps__pacing__token_bucket|apps/pacing/token_bucket.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_site|apps/company_intel/sources/waas_site.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__batch|apps/email_discovery/processing/batch.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`

## Related tests

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

