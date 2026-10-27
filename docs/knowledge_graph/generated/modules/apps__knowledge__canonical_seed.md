---
kind: source-module
source_path: apps/knowledge/canonical_seed.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 770d937ce58ff839dc78a667a7fc6dc048175ca019db94bc5d7177c77acf80a2
---

# apps/knowledge/canonical_seed.py

> Canonical candidate truth seed per contract §§1-2. Every fact carries: key, value, value_type, context, source, source_reference, confidence, valid_from, valid_to, status.

Generated structural note. Source file is authoritative: `apps/knowledge/canonical_seed.py` (sha256 `770d937ce58ff839…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/canonical_seed.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11695 bytes |
| Source sha256 | `770d937ce58ff839dc78a667a7fc6dc048175ca019db94bc5d7177c77acf80a2` |

## Entry points

- `seed_canonical_facts` (public_function, line 197)

## Classes

- None.

## Functions

- `seed_canonical_facts(store)` (line 197) — Seed canonical facts into a FactStore. Returns stats.

## Imports (first-party)

- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`

## Dependents

- [[scripts__migrate_truth_contract|scripts/migrate_truth_contract.py]] — evidence: `static_import`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `static_import`

## Related tests

- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

