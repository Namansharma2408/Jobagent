---
kind: source-module
source_path: apps/discovery/scoring.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 70b64b381472d7fde3b02115a06c9c3fea2e8232a84365bded01739a57801197
---

# apps/discovery/scoring.py

> Deterministic scoring; no LLM required.

Generated structural note. Source file is authoritative: `apps/discovery/scoring.py` (sha256 `70b64b381472d7fd…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/scoring.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1261 bytes |
| Source sha256 | `70b64b381472d7fde3b02115a06c9c3fea2e8232a84365bded01739a57801197` |

## Entry points

- `JobScore` (public_class, line 9) — via `dataclass`
- `score_job` (public_function, line 15)

## Classes

- `JobScore` (line 9)

## Functions

- `score_job(job, *, keywords: tuple[str, ...]=(), threshold: float=75.0)` (line 15)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

