---
kind: source-module
source_path: apps/discovery/identity.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 9730184c938b4c357f8f38187f63872f46399f138f189ecfa0fee16a042dc501
---

# apps/discovery/identity.py

> Deterministic job identity and URL canonicalization.

Generated structural note. Source file is authoritative: `apps/discovery/identity.py` (sha256 `9730184c938b4c35…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/identity.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2345 bytes |
| Source sha256 | `9730184c938b4c357f8f38187f63872f46399f138f189ecfa0fee16a042dc501` |

## Entry points

- `canonicalize_url` (public_function, line 20)
- `job_identity` (public_function, line 46)
- `content_hash` (public_function, line 55)
- `job_content_hash` (public_function, line 59)

## Classes

- None.

## Functions

- `canonicalize_url(url: str)` (line 20)
- `job_identity(provider: str, external_job_id: str | None, canonical_url: str)` (line 46)
- `content_hash(text: str | None)` (line 55)
- `job_content_hash(normalized)` (line 59) — Deterministic hash over mutable discovery fields (Phase 22). Covers title, description, location, remote, employment type, compensation, application URL, workplace type, and department — everything d…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__providers__fake|apps/discovery/providers/fake.py]] — evidence: `static_import`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `static_import`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `test_reference`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_identity|tests/browser/test_identity.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

