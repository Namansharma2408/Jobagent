---
kind: source-module
source_path: apps/leadgen/dedup.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: ad02262d1ccb3bbf98a732e9ef0d10be3e643de99a86760714e6d116db1cec8d
---

# apps/leadgen/dedup.py

> Deduplication of contacts. The hierarchy (highest confidence first): 1. a stable authorized source id (``source_name`` + ``source_record_id``); 2. a canonical professional profile URL; 3. normalized name + company + current title; 4. fuzzy matching (spelling, punctuation and transliteration variants) - only when the company also matches, so two people with the same name at different employers are…

Generated structural note. Source file is authoritative: `apps/leadgen/dedup.py` (sha256 `ad02262d1ccb3bbf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/dedup.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9192 bytes |
| Source sha256 | `ad02262d1ccb3bbf98a732e9ef0d10be3e643de99a86760714e6d116db1cec8d` |

## Entry points

- `DuplicateGroup` (public_class, line 45) — via `dataclass`
- `DedupStats` (public_class, line 56) — via `dataclass`
- `source_reliability` (public_function, line 67)
- `normalize_company_key` (public_function, line 71)
- `name_similarity` (public_function, line 123)
- `title_similarity` (public_function, line 134)
- `find_duplicates` (public_function, line 156)
- `summarize` (public_function, line 272)

## Classes

- `DuplicateGroup` (line 45) — A set of records that describe the same person.
- `DedupStats` (line 56)
  - methods: `unique`
- `_UnionFind` (line 101)
  - methods: `__init__`, `add`, `find`, `union`

## Functions

- `source_reliability(source_name: str | None)` (line 67)
- `normalize_company_key(company_name: str | None, website: str | None=None)` (line 71) — Company key used for duplicate matching (domain wins when known).
- `_profile_key(url: str | None)` (line 76)
- `_completeness(contact)` (line 87)
- `name_similarity(left: str | None, right: str | None)` (line 123) — Similarity of two names (0..1), accent/case insensitive.
- `title_similarity(left: str | None, right: str | None)` (line 134)
- `_primary_score(contact)` (line 144) — Sort key for choosing the primary record of a group.
- `find_duplicates(contacts: list, *, name_similarity_threshold: float=DEFAULT_NAME_SIMILARITY, title_similarity_threshold: float=DEFAULT_TITLE_SIMILARITY)` (line 156) — Group contacts that describe the same person. ``contacts`` is a list of Django ``Contact`` instances (or any object with the same attributes). The result only contains groups with more than one membe…
- `summarize(contacts: list, groups: list[DuplicateGroup])` (line 272)

## Imports (first-party)

- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[tests__test_leadgen_dedup|tests/test_leadgen_dedup.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_dedup|tests/test_leadgen_dedup.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

