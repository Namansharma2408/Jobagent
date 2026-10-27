---
kind: source-module
source_path: apps/observability/code_stats.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 8c9e5806e0fa24e4cb52a17c99a410eda345e5d0de475f5939574d9ab3c92aea
---

# apps/observability/code_stats.py

> In-process CODE counter — Phase 6 item 37. CODEs emitted through `field_trace.log_field_event` are counted directly. All other `logging`-based emissions containing `CODE=<NAME>` are counted by the root-logger filter installed via `install()` (wired from `apps.core.logging.setup_logging`). Print-based sites call `record()` explicitly.

Generated structural note. Source file is authoritative: `apps/observability/code_stats.py` (sha256 `8c9e5806e0fa24e4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/code_stats.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2745 bytes |
| Source sha256 | `8c9e5806e0fa24e4cb52a17c99a410eda345e5d0de475f5939574d9ab3c92aea` |

## Entry points

- `record` (public_function, line 22)
- `summary` (public_function, line 28)
- `reset` (public_function, line 33)
- `install` (public_function, line 82)

## Classes

- `_CodeCountingFilter` (line 37) — inherits logging.Filter — Count CODE= tokens on every log record (all loggers).
  - methods: `filter`

## Functions

- `record(code: str)` (line 22)
- `summary()` (line 28)
- `reset()` (line 33)
- `_ensure_handler_filters()` (line 58) — Attach the shared filter to any root handler missing it. `basicConfig(force=True)` replaces handlers, which would silently drop the counter. Re-ensuring on every record/summary keeps the count exact…
- `install()` (line 82) — Attach the counting filter (idempotent). NOTE: `Logger.addFilter` on the root logger does NOT see records created by child loggers (filters are checked on the originating logger only). The filter is…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_opencode_provider|tests/test_opencode_provider.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

