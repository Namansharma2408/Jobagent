---
kind: source-module
source_path: apps/profile/aliases.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 51fabe428bcc4030362b42308572ced7b4659331b04b1361449fc2290d2e3cac
---

# apps/profile/aliases.py

> Canonical-key aliases. Codecs, not truth: they resolve to one canonical key.

Generated structural note. Source file is authoritative: `apps/profile/aliases.py` (sha256 `51fabe428bcc4030…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/aliases.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6336 bytes |
| Source sha256 | `51fabe428bcc4030362b42308572ced7b4659331b04b1361449fc2290d2e3cac` |

## Entry points

- `canonicalize` (public_function, line 138)

## Classes

- None.

## Functions

- `canonicalize(key: str)` (line 138)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__profile__importer|apps/profile/importer.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `static_import`

## Related tests

- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

