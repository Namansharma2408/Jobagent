---
kind: source-module
source_path: apps/outreach/discovery/scoring.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 68e7e0605ce70302b709800373bba4d568a99634fd47a33a1bd0397e9ff7812a
---

# apps/outreach/discovery/scoring.py

> Deterministic scoring for discovered profiles. The score is a *ranking* signal, never a gate. Every point that is added or removed is recorded in the explanation, so a score can always be audited against the profile that produced it. Weights (configurable, see ``config/discovery.yaml``):: +40 explicit recruiter / talent acquisition title +30 HR or people leadership +30 founder, CEO, owner or mana…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/scoring.py` (sha256 `68e7e0605ce70302…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/scoring.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6889 bytes |
| Source sha256 | `68e7e0605ce70302b709800373bba4d568a99634fd47a33a1bd0397e9ff7812a` |

## Entry points

- `ScoreResult` (public_class, line 79) — via `dataclass`
- `score_profile` (public_function, line 114)

## Classes

- `ScoreResult` (line 79) — A score with its explanation.
  - methods: `is_qualified`, `to_dict`

## Functions

- `_evidence_phrases(text: str)` (line 109)
- `score_profile(classification: RoleClassification, *, headline: str='', company_context: bool=False, hiring_evidence: bool=False, weights: dict[str, int] | None=None)` (line 114) — Score one classified profile. ``company_context`` True when the profile names a company in the target industry (software / technology). It is a *context* signal, never a substitute for a role. ``hiri…

## Imports (first-party)

- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

