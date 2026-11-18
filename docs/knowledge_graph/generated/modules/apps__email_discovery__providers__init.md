---
kind: source-module
source_path: apps/email_discovery/providers/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 5309562405b420e3b804d82e8a97d4645fcd38169b0efac6288d0d6b088c38cd
---

# apps/email_discovery/providers/__init__.py

> Email Discovery Providers.

Generated structural note. Source file is authoritative: `apps/email_discovery/providers/__init__.py` (sha256 `5309562405b420e3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/providers/__init__.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 554 bytes |
| Source sha256 | `5309562405b420e3b804d82e8a97d4645fcd38169b0efac6288d0d6b088c38cd` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__mcp_client|apps/email_discovery/providers/mcp_client.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__api__views|apps/email_discovery/api/views.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_discover|apps/email_discovery/management/commands/email_discover.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_verify|apps/email_discovery/management/commands/email_verify.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__batch|apps/email_discovery/processing/batch.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

