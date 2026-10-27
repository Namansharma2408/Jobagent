---
kind: source-module
source_path: apps/pacing/config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: de9cf366689a90882dbafe0e97ab402fd9349b154c3ab632712590d225900553
---

# apps/pacing/config.py

> Centralized automation configuration. Loads ``config/automation.yaml`` (overridable via the ``AUTOMATION_CONFIG_PATH`` environment variable) and overlays environment variable overrides. No business logic may hardcode the values defined here; import :func:`get_automation_config` instead.

Generated structural note. Source file is authoritative: `apps/pacing/config.py` (sha256 `de9cf366689a9088…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/config.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7761 bytes |
| Source sha256 | `de9cf366689a90882dbafe0e97ab402fd9349b154c3ab632712590d225900553` |

## Entry points

- `DelayRange` (public_class, line 22) — via `dataclass(frozen=True)`
- `PacingConfig` (public_class, line 34) — via `dataclass(frozen=True)`
- `RetryConfig` (public_class, line 47) — via `dataclass(frozen=True)`
- `CircuitBreakerConfig` (public_class, line 55) — via `dataclass(frozen=True)`
- `ProviderPolicy` (public_class, line 62) — via `dataclass(frozen=True)`
- `AutomationConfig` (public_class, line 78) — via `dataclass(frozen=True)`
- `load_automation_config` (public_function, line 140)
- `get_automation_config` (public_function, line 219)
- `override_automation_config` (public_function, line 226)

## Classes

- `DelayRange` (line 22)
  - methods: `__post_init__`
- `PacingConfig` (line 34)
- `RetryConfig` (line 47)
- `CircuitBreakerConfig` (line 55)
- `ProviderPolicy` (line 62) — Per-provider policy: pacing, limiter, circuit breaker, autonomy.
- `AutomationConfig` (line 78)
  - methods: `provider`

## Functions

- `_delay_range(raw: Any)` (line 98)
- `_retry(raw: Any)` (line 109)
- `_circuit(raw: Any)` (line 124)
- `load_automation_config(path: str | os.PathLike[str] | None=None)` (line 140)
- `get_automation_config(refresh: bool=False)` (line 219)
- `override_automation_config(config: AutomationConfig)` (line 226) — Test hook: replace the cached configuration.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `static_import`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`

## Related tests

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `AUTOMATION_CONFIG_PATH`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

