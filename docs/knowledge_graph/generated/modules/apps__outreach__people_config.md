---
kind: source-module
source_path: apps/outreach/people_config.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 430f26b75d1aade291791f8bffecd116f266ca1731ffff3b20b8ef221043b21f
---

# apps/outreach/people_config.py

> Centralized People-page campaign configuration. Configuration precedence: 1. Explicit function argument for config file path 2. PEOPLE_CAMPAIGN_CONFIG environment variable 3. config/people_campaign.yaml For individual settings: 1. PEOPLE_* environment override 2. YAML value 3. dataclass default All values are validated strictly. In particular, invalid boolean environment variables never silently…

Generated structural note. Source file is authoritative: `apps/outreach/people_config.py` (sha256 `430f26b75d1aade2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/people_config.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13121 bytes |
| Source sha256 | `430f26b75d1aade291791f8bffecd116f266ca1731ffff3b20b8ef221043b21f` |

## Entry points

- `DelayRangeMs` (public_class, line 49) — via `dataclass(frozen=True)`
- `PeopleCampaignConfig` (public_class, line 55) — via `dataclass(frozen=True)`
- `load_people_campaign_config` (public_function, line 190)
- `load_company_urls` (public_function, line 383)
- `get_people_campaign_config` (public_function, line 426)
- `override_people_campaign_config` (public_function, line 437)

## Classes

- `DelayRangeMs` (line 49)
- `PeopleCampaignConfig` (line 55)
  - methods: `delay_for`

## Functions

- `_parse_delay(raw: Any)` (line 95)
- `_env_bool(name: str, default: bool)` (line 127)
- `_env_int(name: str, default: int)` (line 151)
- `_env_float(name: str, default: float)` (line 168)
- `_validate_positive_or_zero(name: str, value: int)` (line 185)
- `load_people_campaign_config(path: str | os.PathLike[str] | None=None)` (line 190)
- `load_company_urls(path: str | os.PathLike[str])` (line 383) — Read and normalize the configured one-URL-per-line company list.
- `get_people_campaign_config(refresh: bool=False)` (line 426)
- `override_people_campaign_config(config: PeopleCampaignConfig | None)` (line 437)

## Imports (first-party)

- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`

## Dependents

- [[apps__configs__admin|apps/configs/admin.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `static_import`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`

## Related tests

- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `test_reference`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `PEOPLE_CAMPAIGN_CONFIG`
- `PEOPLE_CLASSIFIER_MODE`
- `PEOPLE_COMPANY_INPUT_FILE`
- `PEOPLE_LOCAL_MODEL`
- `PEOPLE_LOCAL_MODEL_HOST`
- `PEOPLE_ZERO_SHOT_ENABLED`

Config/data paths:
- `data/data/people_campaign_companies.txt`
- `data/people_outreach_log.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

