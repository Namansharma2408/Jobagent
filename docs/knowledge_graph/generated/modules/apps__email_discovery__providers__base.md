---
kind: source-module
source_path: apps/email_discovery/providers/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 69dbe5a0e8e69469d73bd222f83da7d56c93cfa860f2f82b74f483c1eff1d50b
---

# apps/email_discovery/providers/base.py

> Base interface for email discovery providers.

Generated structural note. Source file is authoritative: `apps/email_discovery/providers/base.py` (sha256 `69dbe5a0e8e69469…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/providers/base.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2761 bytes |
| Source sha256 | `69dbe5a0e8e69469d73bd222f83da7d56c93cfa860f2f82b74f483c1eff1d50b` |

## Entry points

- `DiscoveryResult` (public_class, line 16) — via `dataclass`
- `EmailDiscoveryProvider` (public_class, line 29)
- `ProviderRegistry` (public_class, line 54)
- `get_provider_registry` (public_function, line 92)

## Classes

- `DiscoveryResult` (line 16) — Result of a discovery attempt.
  - methods: `__post_init__`
- `EmailDiscoveryProvider` (line 29) — inherits ABC — Abstract base class for email discovery providers.
  - methods: `discover`, `health_check`, `close`
- `ProviderRegistry` (line 54) — Registry for email discovery providers.
  - methods: `__init__`, `register`, `get_all`, `get_enabled`, `_is_enabled`

## Functions

- `get_provider_registry()` (line 92)

## Imports (first-party)

- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__discovery__company_resolver|apps/email_discovery/discovery/company_resolver.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__database|apps/email_discovery/discovery/database.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__pattern_inference|apps/email_discovery/discovery/pattern_inference.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__public_web|apps/email_discovery/discovery/public_web.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__init|apps/email_discovery/providers/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_batch_processor|apps/email_discovery/tests/test_batch_processor.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

