---
kind: source-module
source_path: apps/core/config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: cfcfc2bacbcfe1723f8b9db6b32d3127fd15d5ddf993774f5e0c05736974b0a0
---

# apps/core/config.py

> Centralized configuration with strict environment parsing and validation. All environment-driven settings live here so configuration failures are reported once, clearly, instead of surfacing later in unrelated workers. Auto-submit remains disabled unless explicitly enabled.

Generated structural note. Source file is authoritative: `apps/core/config.py` (sha256 `cfcfc2bacbcfe172…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/config.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8678 bytes |
| Source sha256 | `cfcfc2bacbcfe1723f8b9db6b32d3127fd15d5ddf993774f5e0c05736974b0a0` |

## Entry points

- `RetrievalWeights` (public_class, line 72) — via `dataclass(frozen=True)`
- `Settings` (public_class, line 85) — via `dataclass(frozen=True)`

## Classes

- `RetrievalWeights` (line 72) — Hybrid ranking weights (workplan §10).
- `Settings` (line 85)
  - methods: `__post_init__`, `ollama_chat_url`, `ollama_embeddings_url`, `ollama_base_url`

## Functions

- `_env(name: str, default: str='')` (line 18)
- `_env_bool(name: str, default: bool=False)` (line 23)
- `_env_int(name: str, default: int, *, minimum: int | None=None, maximum: int | None=None)` (line 35)
- `_env_float(name: str, default: float, *, minimum: float | None=None, maximum: float | None=None)` (line 52)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__core__management__commands__jobagent_health|apps/core/management/commands/jobagent_health.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[scripts__migrate_knowledge_to_graph|scripts/migrate_knowledge_to_graph.py]] — evidence: `static_import`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `static_import`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `static_import`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `static_import`
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `test_reference`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `test_reference`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `test_reference`
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

