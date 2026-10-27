---
kind: source-module
source_path: apps/leadgen/config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 14e0897ac54c27070d038ce19ae96bb2476448e04cddb908c985c4c1f13794b4
---

# apps/leadgen/config.py

> Runtime configuration for the lead-discovery subsystem. Configuration lives in ``config/leadgen.yaml`` (override the path with ``LEADGEN_CONFIG``). Secrets are never stored in the file: a source only names the *environment variable* that holds its credential. Every getter is cheap and the file is parsed once per process; unknown keys are preserved in ``raw`` so an operator can extend the file wit…

Generated structural note. Source file is authoritative: `apps/leadgen/config.py` (sha256 `14e0897ac54c2707…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/config.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9802 bytes |
| Source sha256 | `14e0897ac54c27070d038ce19ae96bb2476448e04cddb908c985c4c1f13794b4` |

## Entry points

- `redact` (public_function, line 94)
- `env_secret` (public_function, line 102)
- `LeadgenConfig` (public_class, line 110) — via `dataclass`
- `load_config` (public_function, line 269)
- `write_config` (public_function, line 287)

## Classes

- `LeadgenConfig` (line 110)
  - methods: `get`, `min_employees`, `max_employees`, `weights`, `score_thresholds`, `retry`, `limits`, `size_bands`, `target`, `target_minimum`, `target_maximum`, `target_default`, `budget`, `sources`, `source`, `export_dir`, `countries`, `regions`, `personas`, `industries`, `safe_source_summary`

## Functions

- `redact(value: Any)` (line 94) — Return a log-safe representation of ``value``.
- `env_secret(env_name: str | None)` (line 102) — Read a secret from the environment (never from the config file).
- `load_config(path: str | os.PathLike | None=None)` (line 269) — Load the leadgen configuration. A missing file is not an error: the built-in defaults are used, which keeps the CLI usable before the operator has configured anything.
- `write_config(data: dict, path: str | os.PathLike | None=None)` (line 287) — Write a configuration file (used by ``configure_sources``).

## Imports (first-party)

- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__cli|apps/leadgen/cli.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__configure_sources|apps/leadgen/management/commands/configure_sources.py]] — evidence: `static_import`
- [[apps__leadgen__scoring|apps/leadgen/scoring.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__licensed_api|apps/leadgen/sources/licensed_api.py]] — evidence: `static_import`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `LEADGEN_CONFIG`

Config/data paths:
- `config/leadgen.example.yaml`
- `config/leadgen.yaml`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

