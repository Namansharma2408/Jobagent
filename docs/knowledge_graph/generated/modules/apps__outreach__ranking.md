---
kind: source-module
source_path: apps/outreach/ranking.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: a2a55ff16ac0871df353e48f2ff69ff79c8f692a36bac62418732556b6f22bc5
---

# apps/outreach/ranking.py

> Explainable target eligibility + ranking. Pipeline stage after role classification: People extracted -> role classification -> eligibility filtering (this module) -> deterministic ranking (this module) -> top N targets per company (cap_targets / select_targets) -> existing connection-state inspection (people_workflow, unchanged) Eligibility (conservative, explicit): Only FOUNDER / ENGINEERING / R…

Generated structural note. Source file is authoritative: `apps/outreach/ranking.py` (sha256 `a2a55ff16ac0871d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/ranking.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13376 bytes |
| Source sha256 | `a2a55ff16ac0871df353e48f2ff69ff79c8f692a36bac62418732556b6f22bc5` |

## Entry points

- `is_eligible` (public_function, line 88)
- `RankedCandidate` (public_class, line 106) — via `dataclass(frozen=True)`
- `rank_score` (public_function, line 201)
- `rank_candidates` (public_function, line 291)
- `cap_targets` (public_function, line 347)
- `select_targets` (public_function, line 354)

## Classes

- `RankedCandidate` (line 106)
  - methods: `to_dict`

## Functions

- `is_eligible(classification: RoleClassification | None)` (line 88) — Return True iff the classification is an eligible outreach target.
- `_classification_signals(classification: RoleClassification)` (line 188)
- `rank_score(classification: RoleClassification, title: str='')` (line 201) — Return (score, reason) for a classified candidate. Category-gated: an ENGINEERING candidate never receives a founder score even when the raw title contains historical founder wording; the classifier'…
- `_dedupe_key(profile_url: str)` (line 283)
- `rank_candidates(records: list[dict])` (line 291) — Classify + eligibility-filter + dedupe + deterministically rank. - Only FOUNDER / ENGINEERING / RECRUITING with confidence >= MIN_ELIGIBLE_CONFIDENCE survive (no UNKNOWN rescue). - Deduplicated by no…
- `cap_targets(ranked: list[RankedCandidate], max_targets: int)` (line 347) — Take the top N already-eligible/ranked candidates.
- `select_targets(records: list[dict], max_targets: int)` (line 354) — Eligibility-filter + rank + cap in one step (counts only eligible).

## Imports (first-party)

- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `static_import`
- [[tests__test_role_classification_regression|tests/test_role_classification_regression.py]] — evidence: `static_import`

## Related tests

- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `test_reference`
- [[tests__test_role_classification_regression|tests/test_role_classification_regression.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

