---
kind: source-module
source_path: apps/profile/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 937e0a7fa8fbafeef3a7b9622fb71cdca59d377f4e5e07472dc5aed1bce6e085
---

# apps/profile/apps.py

Generated structural note. Source file is authoritative: `apps/profile/apps.py` (sha256 `937e0a7fa8fbafee…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/apps.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 232 bytes |
| Source sha256 | `937e0a7fa8fbafeef3a7b9622fb71cdca59d377f4e5e07472dc5aed1bce6e085` |

## Entry points

- `ProfileConfig` (public_class, line 6)
- `profile` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `ProfileConfig` (line 6) — inherits AppConfig

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

