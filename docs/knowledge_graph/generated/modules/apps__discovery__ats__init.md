---
kind: source-module
source_path: apps/discovery/ats/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: a2d5335e0713040fb19aa477fea5618bf0a179ecbb9530b199ae2515804861df
---

# apps/discovery/ats/__init__.py

> ATS-first discovery layer. Public, browser-less job discovery for ATS providers (greenhouse, lever, ashby). Uses each provider's official public job-posting interface over plain HTTP — never Playwright, never authentication, never evasion. Conventions follow the existing codebase: - logging via :mod:`logging` (``logger = logging.getLogger(__name__)``) - pacing via :mod:`apps.pacing` (token bucket…

Generated structural note. Source file is authoritative: `apps/discovery/ats/__init__.py` (sha256 `a2d5335e0713040f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/__init__.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 731 bytes |
| Source sha256 | `a2d5335e0713040fb19aa477fea5618bf0a179ecbb9530b199ae2515804861df` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__ats__registry|apps/discovery/ats/registry.py]] — evidence: `static_import`

## Dependents

- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

