---
kind: source-module
source_path: apps/leadgen/migrations/0002_contact_name_obfuscated_and_more.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: ca5074f01b12c7cfb0a57bf7678bc6af2ff3055788fbc4b8b70349f37aa44acf
---

# apps/leadgen/migrations/0002_contact_name_obfuscated_and_more.py

Generated structural note. Source file is authoritative: `apps/leadgen/migrations/0002_contact_name_obfuscated_and_more.py` (sha256 `ca5074f01b12c7cf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/migrations/0002_contact_name_obfuscated_and_more.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1263 bytes |
| Source sha256 | `ca5074f01b12c7cfb0a57bf7678bc6af2ff3055788fbc4b8b70349f37aa44acf` |

## Entry points

- `Migration` (public_class, line 6)

## Classes

- `Migration` (line 6) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

