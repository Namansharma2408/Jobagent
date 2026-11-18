---
kind: source-module
source_path: apps/email_discovery/processing/deduplication.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 8f71bedbb53973a70ba7c26de0de3268548eea457c1254c35d61e1c5db53212f
---

# apps/email_discovery/processing/deduplication.py

> Candidate Deduplication — merge duplicate email candidates.

Generated structural note. Source file is authoritative: `apps/email_discovery/processing/deduplication.py` (sha256 `8f71bedbb53973a7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/processing/deduplication.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1334 bytes |
| Source sha256 | `8f71bedbb53973a70ba7c26de0de3268548eea457c1254c35d61e1c5db53212f` |

## Entry points

- `deduplicate_candidates` (public_function, line 8)
- `deduplicate_all_contacts` (public_function, line 39)

## Classes

- None.

## Functions

- `deduplicate_candidates(contact)` (line 8) — Deduplicate email candidates for a contact. Keeps the candidate with highest discovery_confidence. Merges evidence from duplicates. Returns number of duplicates removed.
- `deduplicate_all_contacts()` (line 39) — Deduplicate candidates across all contacts.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__processing__init|apps/email_discovery/processing/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

