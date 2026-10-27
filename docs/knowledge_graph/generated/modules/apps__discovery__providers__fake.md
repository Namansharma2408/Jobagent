---
kind: source-module
source_path: apps/discovery/providers/fake.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: f23947850e0fddded40124ade894952b265c25ab88243918cfebc50f65bf07fe
---

# apps/discovery/providers/fake.py

> Deterministic provider used by tests and dry runs.

Generated structural note. Source file is authoritative: `apps/discovery/providers/fake.py` (sha256 `f23947850e0fddde…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/providers/fake.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1618 bytes |
| Source sha256 | `f23947850e0fddded40124ade894952b265c25ab88243918cfebc50f65bf07fe` |

## Entry points

- `FakeDiscoveryProvider` (public_class, line 13)

## Classes

- `FakeDiscoveryProvider` (line 13)
  - methods: `__init__`, `search`, `fetch_job`, `normalize`

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `static_import`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__management__commands__discovery_run|apps/discovery/management/commands/discovery_run.py]] — evidence: `static_import`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

