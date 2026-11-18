---
kind: source-module
source_path: apps/configs/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: b6dcc67abd4ef0694b981d77f06c50857204d24347d6545a4d5f1a8c3fbec675
---

# apps/configs/admin.py

Generated structural note. Source file is authoritative: `apps/configs/admin.py` (sha256 `b6dcc67abd4ef069…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/admin.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 45076 bytes |
| Source sha256 | `b6dcc67abd4ef0694b981d77f06c50857204d24347d6545a4d5f1a8c3fbec675` |

## Entry points

- `AdminRunController` (public_class, line 34)
- `JobAgentConfigAdmin` (public_class, line 381) — via `admin.register(JobAgentConfig)`
- `SearchKeywordAdmin` (public_class, line 523) — via `admin.register(SearchKeyword)`
- `SearchRunStatInline` (public_class, line 621)
- `SearchRunStatAdmin` (public_class, line 647) — via `admin.register(SearchRunStat)`
- `ProcessedJobAdmin` (public_class, line 695) — via `admin.register(ProcessedJob)`
- `AgentRunAdmin` (public_class, line 801) — via `admin.register(AgentRun)`
- `dashboard_start_view` (public_function, line 1483)
- `AgentErrorAdmin` (public_class, line 1516) — via `admin.register(AgentError)`
- `CareerPageAdmin` (public_class, line 1629) — via `admin.register(CareerPage)`

## Classes

- `AdminRunController` (line 34) — Local development runner for Django Admin. Intentionally supports one active subprocess per Django process.
  - methods: `__init__`
- `JobAgentConfigAdmin` (line 381) — inherits admin.ModelAdmin
  - methods: `has_add_permission`, `has_delete_permission`, `changelist_view`
- `SearchKeywordAdmin` (line 523) — inherits admin.ModelAdmin
  - methods: `unique_ratio`, `enable_selected`, `disable_selected`, `reset_statistics`
- `SearchRunStatInline` (line 621) — inherits admin.TabularInline
- `SearchRunStatAdmin` (line 647) — inherits admin.ModelAdmin
  - methods: `unique_ratio`, `has_module_permission`, `has_add_permission`
- `ProcessedJobAdmin` (line 695) — inherits admin.ModelAdmin
  - methods: `title_display`, `status_display`, `reset_to_discovered`, `mark_skipped`
- `AgentRunAdmin` (line 801) — inherits admin.ModelAdmin
  - methods: `status_display`, `duration_display`, `run_controls`, `get_urls`, `start_run_view`, `stop_run_view`, `has_add_permission`, `has_delete_permission`, `dashboard_overview_view`, `dashboard_recent_runs_view`, `dashboard_people_view`, `dashboard_people_stop_view`, `start_new_run_view`
- `AgentErrorAdmin` (line 1516) — inherits admin.ModelAdmin
  - methods: `severity_display`, `message_display`, `stacktrace_display`
- `CareerPageAdmin` (line 1629) — inherits admin.ModelAdmin
  - methods: `comment_display`, `has_module_permission`

## Functions

- `_repo_root()` (line 50)
- `_people_input_path()` (line 54)
- `_people_form_data(data)` (line 61)
- `_save_people_urls(urls)` (line 98)
- `_people_dashboard_settings_path()` (line 107)
- `_save_people_dashboard_settings(limits)` (line 111)
- `_read_log_tail(path: Path, max_bytes: int=32768)` (line 119)
- `_log_path(run_id: int)` (line 128)
- `_build_run_command(run: AgentRun)` (line 138) — Translate AgentRun runtime options into main.py CLI arguments. Search configuration itself is read by main.py from the canonical Django-backed configuration.
- `_start_agent_process(run_id: int)` (line 202)
- `_launch_run(run: AgentRun)` (line 313) — Launch exactly one Admin-controlled run.
- `_create_run_from_config()` (line 343) — Create a new LinkedIn run using the current configuration.
- `dashboard_start_view(self, request)` (line 1483)

## Imports (first-party)

- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`
- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`
- [[apps__core__layout|apps/core/layout.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

