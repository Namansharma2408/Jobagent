---
kind: source-module
source_path: apps/email_discovery/config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: ccba6952941b3d31961bcf1f2422ff6a0f6689ff389aa98ed57561aba702b2c0
---

# apps/email_discovery/config.py

> Email Discovery Configuration. Loads ``config/email_discovery.yaml`` (overridable via the ``EMAIL_DISCOVERY_CONFIG_PATH`` environment variable) and overlays environment variable overrides.

Generated structural note. Source file is authoritative: `apps/email_discovery/config.py` (sha256 `ccba6952941b3d31…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/config.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5831 bytes |
| Source sha256 | `ccba6952941b3d31961bcf1f2422ff6a0f6689ff389aa98ed57561aba702b2c0` |

## Entry points

- `BatchConfig` (public_class, line 22) — via `dataclass(frozen=True)`
- `CrawlingConfig` (public_class, line 29) — via `dataclass(frozen=True)`
- `VerificationConfig` (public_class, line 36) — via `dataclass(frozen=True)`
- `ScoringConfig` (public_class, line 45) — via `dataclass(frozen=True)`
- `StorageConfig` (public_class, line 51) — via `dataclass(frozen=True)`
- `ProvidersConfig` (public_class, line 57) — via `dataclass(frozen=True)`
- `LimitsConfig` (public_class, line 68) — via `dataclass(frozen=True)`
- `EmailDiscoveryConfig` (public_class, line 75) — via `dataclass(frozen=True)`
- `load_email_discovery_config` (public_function, line 93)
- `get_email_discovery_config` (public_function, line 175)
- `override_email_discovery_config` (public_function, line 182)

## Classes

- `BatchConfig` (line 22)
- `CrawlingConfig` (line 29)
- `VerificationConfig` (line 36)
- `ScoringConfig` (line 45)
- `StorageConfig` (line 51)
- `ProvidersConfig` (line 57)
- `LimitsConfig` (line 68)
- `EmailDiscoveryConfig` (line 75)

## Functions

- `_load_yaml(path: Path)` (line 87)
- `load_email_discovery_config(path: str | os.PathLike[str] | None=None)` (line 93)
- `get_email_discovery_config(refresh: bool=False)` (line 175)
- `override_email_discovery_config(config: EmailDiscoveryConfig)` (line 182) — Test hook: replace the cached configuration.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__email_discovery__api__views|apps/email_discovery/api/views.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_discover|apps/email_discovery/management/commands/email_discover.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_verify|apps/email_discovery/management/commands/email_verify.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__batch|apps/email_discovery/processing/batch.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__mcp_client|apps/email_discovery/providers/mcp_client.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_batch_processor|apps/email_discovery/tests/test_batch_processor.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `EMAIL_DISCOVERY_CONFIG_PATH`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

