---
kind: source-module
source_path: apps/email_discovery/providers/mcp_client.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 6f90630f5f1ff1ccd82cc2d66ba2595aed0e175490adf4da3a23a09de10a902d
---

# apps/email_discovery/providers/mcp_client.py

> MCP Client for external email verification services (OpenLeads, OpenEnrich).

Generated structural note. Source file is authoritative: `apps/email_discovery/providers/mcp_client.py` (sha256 `6f90630f5f1ff1cc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/providers/mcp_client.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3603 bytes |
| Source sha256 | `6f90630f5f1ff1ccd82cc2d66ba2595aed0e175490adf4da3a23a09de10a902d` |

## Entry points

- `MCPClient` (public_class, line 14)

## Classes

- `MCPClient` (line 14) — Client for communicating with OpenLeads/OpenEnrich MCP servers.
  - methods: `__init__`, `start_openleads`, `start_openenrich`, `call_openleads`, `call_openenrich`, `_mcp_call`, `verify_email_smtp`, `enrich_person`, `close`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__providers__init|apps/email_discovery/providers/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

