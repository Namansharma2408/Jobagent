---
kind: source-module
source_path: apps/observability/field_trace.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 0bf94443673c55c643d9732947698c6699b72a364f03ec86e1eebfb20c0d6c1c
---

# apps/observability/field_trace.py

> Field lifecycle + correlation logging — Phase 0 items 1, 3, 5, 6, 7. Every log line in the form pipeline should carry: [run=<run_id> app=<app_id> job=<job_id> pass=<n> field=<field_id> state=<state>] Helpers here build that prefix and emit the structured lifecycle: FIELD_DISCOVERED -> RESOLVER -> EXECUTOR (before/after) -> VERIFY with PII masking applied at the format site. Usage: from apps.obser…

Generated structural note. Source file is authoritative: `apps/observability/field_trace.py` (sha256 `0bf94443673c55c6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/field_trace.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4296 bytes |
| Source sha256 | `0bf94443673c55c643d9732947698c6699b72a364f03ec86e1eebfb20c0d6c1c` |

## Entry points

- `format_prefix` (public_function, line 24)
- `log_field_event` (public_function, line 60)
- `log_resolver_candidates` (public_function, line 98)

## Classes

- None.

## Functions

- `format_prefix(*, run_id: str='', application_id: str='', job_id: str='', form_pass: Any='', field_id: str='', state: str='')` (line 24)
- `_kv(key: str, value: object, *, hint: str='', max_len: int=120)` (line 52)
- `log_field_event(logger: logging.Logger, event: str, prefix: str, level: int=logging.INFO, code: str='', **fields: Any)` (line 60) — Emit a single structured field-lifecycle line. `question`/`answer`-like values are masked/truncated automatically.
- `log_resolver_candidates(logger: logging.Logger, prefix: str, *, question: str, kind: str, required: bool, candidates: list[dict], selected: dict | None=None, level: int=logging.DEBUG)` (line 98) — Phase 0 item 5: log all retrieval candidates + selected one.

## Imports (first-party)

- [[apps__observability__pii|apps/observability/pii.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__observability__context|apps/observability/context.py]] — evidence: `static_import`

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

