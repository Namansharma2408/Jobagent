---
kind: source-module
source_path: apps/email_discovery/providers/registry.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 4801904f5e8c6f3dd317f7dfebb5c58f4106ad5c21a0f8db7b5083a7d1f51c5d
---

# apps/email_discovery/providers/registry.py

> Provider Registry — builds and manages email discovery providers.

Generated structural note. Source file is authoritative: `apps/email_discovery/providers/registry.py` (sha256 `4801904f5e8c6f3d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/providers/registry.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1581 bytes |
| Source sha256 | `4801904f5e8c6f3dd317f7dfebb5c58f4106ad5c21a0f8db7b5083a7d1f51c5d` |

## Entry points

- `build_providers` (public_function, line 13)
- `build_mcp_client` (public_function, line 32)

## Classes

- None.

## Functions

- `build_providers(config: 'EmailDiscoveryConfig')` (line 13) — Build and register all providers based on config.
- `build_mcp_client(config: 'EmailDiscoveryConfig')` (line 32) — Build MCP client if external verification is enabled.

## Imports (first-party)

- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__company_resolver|apps/email_discovery/discovery/company_resolver.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__database|apps/email_discovery/discovery/database.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__pattern_inference|apps/email_discovery/discovery/pattern_inference.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__public_web|apps/email_discovery/discovery/public_web.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__mcp_client|apps/email_discovery/providers/mcp_client.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__providers__init|apps/email_discovery/providers/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

