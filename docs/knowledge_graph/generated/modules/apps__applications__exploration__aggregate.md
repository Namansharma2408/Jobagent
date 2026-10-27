---
kind: source-module
source_path: apps/applications/exploration/aggregate.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 3b7192cce6350757ed4c10cde42febafc76f511ec2a26aacf6bb2cc7fb69fadc
---

# apps/applications/exploration/aggregate.py

> Provider comparison + gap reports over exploration artifacts.

Generated structural note. Source file is authoritative: `apps/applications/exploration/aggregate.py` (sha256 `3b7192cce6350757…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/aggregate.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6135 bytes |
| Source sha256 | `3b7192cce6350757ed4c10cde42febafc76f511ec2a26aacf6bb2cc7fb69fadc` |

## Entry points

- `load_results` (public_function, line 11)
- `load_questions` (public_function, line 34)
- `load_fields` (public_function, line 59)
- `provider_comparison` (public_function, line 85)
- `ontology_gaps` (public_function, line 113)
- `control_gaps` (public_function, line 133)

## Classes

- None.

## Functions

- `load_results(root: Path, *, dedupe: bool=True)` (line 11) — Load flow results; dedupe keeps the newest artifact per (provider, job_id) since resume runs revisit the same jobs.
- `load_questions(root: Path)` (line 34)
- `load_fields(root: Path)` (line 59) — Newest fields_postfill per (provider, job) — mirrors results dedupe.
- `provider_comparison(results: list[dict[str, Any]])` (line 85)
- `ontology_gaps(questions: list[dict[str, Any]], *, top_n: int=30)` (line 113)
- `control_gaps(fields: list[dict[str, Any]])` (line 133)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

