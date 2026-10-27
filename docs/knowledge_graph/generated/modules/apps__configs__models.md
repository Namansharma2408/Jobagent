---
kind: source-module
source_path: apps/configs/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: aef768785aa326f21ebc780a3d64d735089aee2f959edd0c7e4337fe22b39d84
---

# apps/configs/models.py

> JobAgent configuration models. These are managed Django models that replace the JSON file configuration. They provide a single source of truth for JobAgent configuration.

Generated structural note. Source file is authoritative: `apps/configs/models.py` (sha256 `aef768785aa326f2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/models.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18092 bytes |
| Source sha256 | `aef768785aa326f21ebc780a3d64d735089aee2f959edd0c7e4337fe22b39d84` |

## Entry points

- `JobAgentConfig` (public_class, line 51)
- `SearchKeyword` (public_class, line 212)
- `AgentRun` (public_class, line 242)
- `SearchRunStat` (public_class, line 303)
- `ProcessedJob` (public_class, line 339)
- `AgentError` (public_class, line 393)
- `CareerPage` (public_class, line 436)
- `get_confirmation_timeout_ms` (public_function, line 474)
- `get_transition_timeout_ms` (public_function, line 480)
- `get_dialog_open_timeout_ms` (public_function, line 486)

## Classes

- `JobAgentConfig` (line 51) — inherits models.Model — Singleton configuration model for JobAgent. Only one instance should exist. Use JobAgentConfig.get_config() to access.
  - methods: `__str__`, `get_config`, `to_search_config_dict`
- `SearchKeyword` (line 212) — inherits models.Model — Individual search keyword with performance tracking.
  - methods: `__str__`, `unique_job_ratio`
- `AgentRun` (line 242) — inherits models.Model — Record of each JobAgent execution run.
  - methods: `__str__`, `duration_seconds`, `is_running`
- `SearchRunStat` (line 303) — inherits models.Model — Search telemetry per keyword per run.
  - methods: `__str__`, `unique_job_ratio`
- `ProcessedJob` (line 339) — inherits models.Model — Persistent record of processed job IDs to avoid re-processing.
  - methods: `__str__`
- `AgentError` (line 393) — inherits models.Model — Operational errors and failures for debugging.
  - methods: `__str__`
- `CareerPage` (line 436) — inherits models.Model — Company career page URLs for direct application.
  - methods: `__str__`

## Functions

- `_merge_board_overrides(stored: dict | None)` (line 38) — The effective per-board overrides: defaults, then the stored ones.
- `_search_config_value(key: str, default: int)` (line 463)
- `get_confirmation_timeout_ms()` (line 474)
- `get_transition_timeout_ms()` (line 480)
- `get_dialog_open_timeout_ms()` (line 486)

## Data model

- `JobAgentConfig` — django model, table `(default table)`
- `SearchKeyword` — django model, table `(default table)`
- `AgentRun` — django model, table `(default table)`
- `SearchRunStat` — django model, table `(default table)`
- `ProcessedJob` — django model, table `(default table)`
- `AgentError` — django model, table `(default table)`
- `CareerPage` — django model, table `(default table)`

## Imports (first-party)

- [[apps__configs__services|apps/configs/services.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__configs__admin|apps/configs/admin.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[apps__configs__apps|apps/configs/apps.py]] — evidence: `static_import`
- [[apps__configs__runtime|apps/configs/runtime.py]] — evidence: `static_import`
- [[apps__configs__services|apps/configs/services.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__discovery_run|apps/discovery/management/commands/discovery_run.py]] — evidence: `static_import`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `static_import`

## Related tests

- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

