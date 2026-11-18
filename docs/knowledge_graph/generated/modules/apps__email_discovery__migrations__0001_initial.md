---
kind: source-module
source_path: apps/email_discovery/migrations/0001_initial.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: cac1cc272755ae036e6d1acc0317312ef9030efe7917c50ba8b6ce1dc4b50ca6
---

# apps/email_discovery/migrations/0001_initial.py

Generated structural note. Source file is authoritative: `apps/email_discovery/migrations/0001_initial.py` (sha256 `cac1cc272755ae03…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/migrations/0001_initial.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9551 bytes |
| Source sha256 | `cac1cc272755ae036e6d1acc0317312ef9030efe7917c50ba8b6ce1dc4b50ca6` |

## Entry points

- `Migration` (public_class, line 8)

## Classes

- `Migration` (line 8) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`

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

