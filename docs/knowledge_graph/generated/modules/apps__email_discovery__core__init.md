---
kind: source-module
source_path: apps/email_discovery/core/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: e144b7d7b80afc1bc762d58c757d8a957eaa44ab097377c965f96c23302ea943
---

# apps/email_discovery/core/__init__.py

> Core Email Discovery Engine.

Generated structural note. Source file is authoritative: `apps/email_discovery/core/__init__.py` (sha256 `e144b7d7b80afc1b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/__init__.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1793 bytes |
| Source sha256 | `e144b7d7b80afc1bc762d58c757d8a957eaa44ab097377c965f96c23302ea943` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__core__candidates|apps/email_discovery/core/candidates.py]] — evidence: `static_import`
- [[apps__email_discovery__core__domain_memory|apps/email_discovery/core/domain_memory.py]] — evidence: `static_import`
- [[apps__email_discovery__core__netcheck|apps/email_discovery/core/netcheck.py]] — evidence: `static_import`
- [[apps__email_discovery__core__patterns|apps/email_discovery/core/patterns.py]] — evidence: `static_import`
- [[apps__email_discovery__core__scoring|apps/email_discovery/core/scoring.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

