---
kind: source-module
source_path: apps/core/resource_monitor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: 602c9dfb1694d8fd38420531b485a3dcedd50d4255bcbe08b3fc5febbc921023
---

# apps/core/resource_monitor.py

Generated structural note. Source file is authoritative: `apps/core/resource_monitor.py` (sha256 `602c9dfb1694d8fd…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/resource_monitor.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5905 bytes |
| Source sha256 | `602c9dfb1694d8fd38420531b485a3dcedd50d4255bcbe08b3fc5febbc921023` |

## Entry points

- `ResourceSnapshot` (public_class, line 15) — via `dataclass`
- `ResourceMonitor` (public_class, line 26)
- `get_resource_monitor` (public_function, line 161)
- `reset_resource_monitor` (public_function, line 168)

## Classes

- `ResourceSnapshot` (line 15) — Snapshot of resource usage.
- `ResourceMonitor` (line 26) — Monitor for detecting resource leaks.
  - methods: `__init__`, `register_page`, `register_context`, `get_current_snapshot`, `check_and_record`, `set_baseline`, `get_history`, `reset`, `get_trend`

## Functions

- `get_resource_monitor()` (line 161)
- `reset_resource_monitor()` (line 168)

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`

## Related tests

- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

