---
kind: source-module
source_path: apps/outreach/discovery/config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 98a390635a4a475ff648e4d64ee00a915a37f90b5ca7fae2def9e2df3b10ebc0
---

# apps/outreach/discovery/config.py

> Configuration of the hiring decision-maker discovery worker. The configuration lives in ``config/discovery.yaml`` (an example ships in ``config/discovery.example.yaml``). Every value has a safe default, so the worker also runs without a configuration file. Precedence: explicit CLI options > environment variables > configuration file > built-in defaults. No secret is ever stored here: a source nam…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/config.py` (sha256 `98a390635a4a475f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/config.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8570 bytes |
| Source sha256 | `98a390635a4a475ff648e4d64ee00a915a37f90b5ca7fae2def9e2df3b10ebc0` |

## Entry points

- `QuerySpec` (public_class, line 51) — via `dataclass`
- `SourceSpec` (public_class, line 75) — via `dataclass`
- `DiscoveryConfig` (public_class, line 86) — via `dataclass`
- `load_config` (public_function, line 224)

## Classes

- `QuerySpec` (line 51) — One planned search.
  - methods: `key`
- `SourceSpec` (line 75) — One configured source.
- `DiscoveryConfig` (line 86) — The effective configuration of a discovery run.
  - methods: `enabled_sources`, `source`, `is_company_context`

## Functions

- `_env_int(name: str, default: int)` (line 33)
- `_env_bool(name: str, default: bool)` (line 43)
- `_as_list(value: Any)` (line 148)
- `_build_queries(payload: dict, default_source: str='')` (line 156)
- `_build_sources(payload: dict)` (line 196)
- `load_config(path: str | os.PathLike | None=None)` (line 224) — Load the discovery configuration. A missing file is not an error: the built-in defaults apply.

## Imports (first-party)

- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/discovery.example.yaml`
- `config/discovery.yaml`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

