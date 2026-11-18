---
kind: source-module
source_path: apps/core/logging.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: b9d6278bdc1e76954a04a46370ddf246e20cdfdd150e74824fd22e3190642f97
---

# apps/core/logging.py

Generated structural note. Source file is authoritative: `apps/core/logging.py` (sha256 `b9d6278bdc1e7695…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/logging.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3770 bytes |
| Source sha256 | `b9d6278bdc1e76954a04a46370ddf246e20cdfdd150e74824fd22e3190642f97` |

## Entry points

- `setup_logging` (public_function, line 8)
- `get_logger` (public_function, line 46)
- `StructuredLogger` (public_class, line 51)
- `log_exception` (public_function, line 91)
- `log_security_event` (public_function, line 103)

## Classes

- `StructuredLogger` (line 51) — Wrapper for structured logging with context.
  - methods: `__init__`, `_log`, `debug`, `info`, `warning`, `error`, `critical`, `with_context`

## Functions

- `setup_logging(level: int=logging.INFO, format_string: str | None=None)` (line 8) — Configure structured logging for the application. Args: level: Logging level (default: INFO) format_string: Custom format string (default: structured format with timestamp, level, module, message) Re…
- `get_logger(name: str)` (line 46) — Get a logger instance for a module.
- `log_exception(logger: logging.Logger, message: str, **kwargs: Any)` (line 91) — Log an exception with full traceback. exc_info defaults to True but an explicit caller value wins: forwarding both unconditionally used to pass exc_info twice, which broke the error handler itself an…
- `log_security_event(logger: logging.Logger, event_type: str, details: str, severity: str='warning', **kwargs: Any)` (line 103) — Log security-related events with appropriate severity.

## Imports (first-party)

- [[apps__observability__code_stats|apps/observability/code_stats.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__core__failure|apps/core/failure.py]] — evidence: `static_import`
- [[apps__core__resource_monitor|apps/core/resource_monitor.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]] — evidence: `static_import`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `static_import`
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

