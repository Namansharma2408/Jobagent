---
kind: source-module
source_path: apps/applications/timing.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 9b8ec95920727231cfb9a83321435b827ae8050adf76cf39fe1ef9f4b1068f6c
---

# apps/applications/timing.py

Generated structural note. Source file is authoritative: `apps/applications/timing.py` (sha256 `9b8ec95920727231…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/timing.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7234 bytes |
| Source sha256 | `9b8ec95920727231cfb9a83321435b827ae8050adf76cf39fe1ef9f4b1068f6c` |

## Entry points

- `StageTimer` (public_class, line 11) — via `dataclass`
- `TimingContext` (public_class, line 76)
- `create_timing_context` (public_function, line 213)

## Classes

- `StageTimer` (line 11) — Lightweight per-job elapsed-time telemetry. Records only durations (milliseconds) and stage names — never applicant answers, secrets, or page content.
  - methods: `begin`, `end`, `record`, `increment`, `get_counter`, `elapsed_ms`, `snapshot`, `snapshot_counters`
- `TimingContext` (line 76) — Structured timing context with correlation IDs and hierarchical stages. Usage: ctx = TimingContext(run_id="R12", app_id="A7", job_id="123456") with ctx.stage("form.scanner"): # do work ctx.record("fo…
  - methods: `__init__`, `correlation_id`, `stage`, `record`, `count`, `_log_timing`, `_log_counter`, `get_summary`
- `_StageContext` (line 172)
  - methods: `__init__`, `__enter__`, `__exit__`, `record_field`

## Functions

- `_should_log_performance()` (line 208) — Check if performance logging is enabled.
- `create_timing_context(run_id: str | None=None, app_id: str | None=None, job_id: str | None=None, company: str | None=None)` (line 213) — Factory for creating a new timing context.
- `_set_observability_context(obs_ctx)` (line 229) — Internal hook for observability integration.

## Imports (first-party)

- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__context_pack|apps/forms/context_pack.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`
- [[apps__observability__context|apps/observability/context.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[scripts__profile_real_browser_8d|scripts/profile_real_browser_8d.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `PERFORMANCE_DEBUG`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

