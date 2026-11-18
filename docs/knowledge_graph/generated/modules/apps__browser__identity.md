---
kind: source-module
source_path: apps/browser/identity.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: f863b0e90157884eeb34c64002be1d55586aa0b8196ac61bd700f98f48bc7299
---

# apps/browser/identity.py

> Verify and cache the Google account attached to the shared profile.

Generated structural note. Source file is authoritative: `apps/browser/identity.py` (sha256 `f863b0e90157884e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/identity.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3623 bytes |
| Source sha256 | `f863b0e90157884eeb34c64002be1d55586aa0b8196ac61bd700f98f48bc7299` |

## Entry points

- `read_marker` (public_function, line 17)
- `write_marker` (public_function, line 25)
- `invalidate_marker` (public_function, line 51)
- `verify_account` (public_function, line 73)

## Classes

- None.

## Functions

- `read_marker()` (line 17)
- `write_marker()` (line 25)
- `invalidate_marker()` (line 51)
- `_marker_is_fresh(marker: dict | None)` (line 58)
- `verify_account(context, *, force: bool=False)` (line 73) — Require the profile to be signed in as the configured owner account.

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`

## Dependents

- [[tests__browser__test_identity|tests/browser/test_identity.py]] — evidence: `static_import`

## Related tests

- [[tests__browser__test_identity|tests/browser/test_identity.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

