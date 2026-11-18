---
kind: source-module
source_path: apps/pacing/config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: b53c53adae3c5179941ab99dcf406560991dda7f3d4900a84a099c1cb8e1a687
---

# apps/pacing/config.py

> Centralized automation configuration. Loads ``config/automation.yaml`` (overridable via the ``AUTOMATION_CONFIG_PATH`` environment variable) and overlays environment variable overrides. No business logic may hardcode the values defined here; import :func:`get_automation_config` instead.

Generated structural note. Source file is authoritative: `apps/pacing/config.py` (sha256 `b53c53adae3c5179…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/config.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8227 bytes |
| Source sha256 | `b53c53adae3c5179941ab99dcf406560991dda7f3d4900a84a099c1cb8e1a687` |

## Entry points

- `DelayRange` (public_class, line 22) — via `dataclass(frozen=True)`
- `PacingConfig` (public_class, line 34) — via `dataclass(frozen=True)`
- `RetryConfig` (public_class, line 47) — via `dataclass(frozen=True)`
- `CircuitBreakerConfig` (public_class, line 55) — via `dataclass(frozen=True)`
- `ProviderPolicy` (public_class, line 62) — via `dataclass(frozen=True)`
- `AutomationConfig` (public_class, line 78) — via `dataclass(frozen=True)`
- `load_automation_config` (public_function, line 144)
- `get_automation_config` (public_function, line 228)
- `override_automation_config` (public_function, line 235)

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

- `_delay_range(raw: Any)` (line 102)
- `_retry(raw: Any)` (line 113)
- `_circuit(raw: Any)` (line 128)
- `load_automation_config(path: str | os.PathLike[str] | None=None)` (line 144)
- `get_automation_config(refresh: bool=False)` (line 228)
- `override_automation_config(config: AutomationConfig)` (line 235) — Test hook: replace the cached configuration.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `static_import`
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

