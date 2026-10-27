---
kind: source-module
source_path: apps/configs/services.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: f625362f3a292ee6a4ce342fce7151d422d34b62ad39ae5015437d94a5e78346
---

# apps/configs/services.py

> Configuration services for JobAgent. Django database is the single source of truth for runtime configuration. Legacy JSON configuration is only used for migration.

Generated structural note. Source file is authoritative: `apps/configs/services.py` (sha256 `f625362f3a292ee6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/services.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11945 bytes |
| Source sha256 | `f625362f3a292ee6a4ce342fce7151d422d34b62ad39ae5015437d94a5e78346` |

## Entry points

- `ConfigurationError` (public_class, line 24)
- `get_jobagent_config` (public_function, line 28)
- `get_search_config` (public_function, line 33)
- `get_enabled_keywords` (public_function, line 39)
- `get_career_pages` (public_function, line 48)
- `get_career_pages_with_comments` (public_function, line 57)
- `record_keyword_result` (public_function, line 66)
- `validate_search_config` (public_function, line 97)
- `load_legacy_search_config` (public_function, line 252)
- `migrate_from_json` (public_function, line 279)
- `get_pending_user_question` (public_function, line 421)

## Classes

- `ConfigurationError` (line 24) — inherits Exception — Raised when JobAgent configuration is invalid.

## Functions

- `get_jobagent_config()` (line 28) — Return the singleton JobAgent configuration.
- `get_search_config()` (line 33) — Return the database configuration in the format expected by the runner.
- `get_enabled_keywords()` (line 39) — Return enabled keywords ordered by priority.
- `get_career_pages()` (line 48) — Return enabled career page URLs.
- `get_career_pages_with_comments()` (line 57) — Return enabled career pages with their comments.
- `record_keyword_result(keyword: str, new_jobs: int=0, duplicate_jobs: int=0)` (line 66) — Update search statistics for a keyword.
- `validate_search_config(config: dict[str, Any])` (line 97) — Validate and normalize runtime JobAgent configuration.
- `load_legacy_search_config()` (line 252) — Load the old JSON config. This exists only for migration/backward compatibility. Runtime code should use get_search_config().
- `migrate_from_json()` (line 279) — Migrate legacy JSON configuration into Django models.
- `get_pending_user_question(application_id: int, question_token: str)` (line 421)

## Imports (first-party)

- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`

## Related tests

- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

