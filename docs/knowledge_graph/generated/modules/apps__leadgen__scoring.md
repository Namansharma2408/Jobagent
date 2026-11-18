---
kind: source-module
source_path: apps/leadgen/scoring.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 23e4265a19a0107012303197ddc33fe0ba9ef7fab8c3e6a275d65cbeff2cc8bf
---

# apps/leadgen/scoring.py

> Lead scoring: a configurable 0-100 relevance score. Scoring ranks records; it never grants eligibility. The hard gates (company size, persona, opt-out) live in :func:`apps.leadgen.companies.size_eligibility` and :func:`apps.leadgen.models.Contact.is_eligible` and are evaluated *before* a score is considered. Weight defaults (configurable in ``config/leadgen.yaml``): ==============================…

Generated structural note. Source file is authoritative: `apps/leadgen/scoring.py` (sha256 `23e4265a19a01070…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/scoring.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6361 bytes |
| Source sha256 | `23e4265a19a0107012303197ddc33fe0ba9ef7fab8c3e6a275d65cbeff2cc8bf` |

## Entry points

- `LeadScore` (public_class, line 58) — via `dataclass`
- `score_contact` (public_function, line 73)
- `score_batch` (public_function, line 178)

## Classes

- `LeadScore` (line 58)
  - methods: `level`

## Functions

- `score_contact(contact, *, weights: dict[str, int] | None=None, min_employees: int=50, max_employees: int=5000)` (line 73) — Score one contact. ``contact`` is a Django ``Contact`` instance (or an object with the same attributes). The returned ``eligible`` flag applies the hard gates; a high score never rescues a failed gat…
- `score_batch(contacts, *, weights: dict[str, int] | None=None, min_employees: int=50, max_employees: int=5000)` (line 178) — Score a batch, keyed by contact id.

## Imports (first-party)

- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

