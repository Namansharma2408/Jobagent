---
kind: source-module
source_path: apps/observability/output.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 2d34486a1214b0541d001e61ab1a05cd1e651d798ad46a18e75284de508ee2d4
---

# apps/observability/output.py

Generated structural note. Source file is authoritative: `apps/observability/output.py` (sha256 `2d34486a1214b054…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/output.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13613 bytes |
| Source sha256 | `2d34486a1214b0541d001e61ab1a05cd1e651d798ad46a18e75284de508ee2d4` |

## Entry points

- `redact_pii` (public_function, line 34)
- `sanitize_dict` (public_function, line 42)
- `JSONReportGenerator` (public_class, line 62)
- `HumanReportGenerator` (public_class, line 125)

## Classes

- `JSONReportGenerator` (line 62) — Generates machine-readable JSON reports.
  - methods: `__init__`, `generate_run_report`, `generate_application_report`, `generate_diagnostic_report`, `write_json`
- `HumanReportGenerator` (line 125) — Generates human-readable text reports.
  - methods: `__init__`, `generate_run_report`, `generate_application_report`, `generate_full_report`, `write_text`

## Functions

- `redact_pii(text: str)` (line 34) — Redact PII from text.
- `sanitize_dict(data: dict[str, Any])` (line 42) — Recursively sanitize a dictionary of PII.

## Imports (first-party)

- [[apps__observability__events|apps/observability/events.py]] — evidence: `static_import`
- [[apps__observability__health|apps/observability/health.py]] — evidence: `static_import`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `static_import`

## Dependents

- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `static_import`

## Related tests

- [[tests__test_observability|tests/test_observability.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

