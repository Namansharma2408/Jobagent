---
kind: source-module
source_path: apps/discovery/providers/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 3ae38146257ee1f5f3fe3de3613df22d5f241f14aeb0eb799ddf78aea454c6bf
---

# apps/discovery/providers/base.py

> Provider contract for discovery.

Generated structural note. Source file is authoritative: `apps/discovery/providers/base.py` (sha256 `3ae38146257ee1f5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/providers/base.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2032 bytes |
| Source sha256 | `3ae38146257ee1f5f3fe3de3613df22d5f241f14aeb0eb799ddf78aea454c6bf` |

## Entry points

- `JobCandidate` (public_class, line 11) — via `dataclass`
- `RawJob` (public_class, line 21) — via `dataclass`
- `NormalizedJob` (public_class, line 34) — via `dataclass`
- `DiscoveryProvider` (public_class, line 65)

## Classes

- `JobCandidate` (line 11)
- `RawJob` (line 21)
- `NormalizedJob` (line 34)
- `DiscoveryProvider` (line 65) — inherits Protocol
  - methods: `search`, `fetch_job`, `normalize`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__providers__init|apps/discovery/providers/__init__.py]] — evidence: `static_import`
- [[apps__discovery__providers__fake|apps/discovery/providers/fake.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

