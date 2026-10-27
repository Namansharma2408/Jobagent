---
kind: source-module
source_path: apps/pacing/handoff.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: c39fd4dc0449fee9a47b4f1cdec647ea10e0db13b19780c0926a09b6f634d572
---

# apps/pacing/handoff.py

> Human handoff: the only safe continuation for protection signals.

Generated structural note. Source file is authoritative: `apps/pacing/handoff.py` (sha256 `c39fd4dc0449fee9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/handoff.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1867 bytes |
| Source sha256 | `c39fd4dc0449fee9a47b4f1cdec647ea10e0db13b19780c0926a09b6f634d572` |

## Entry points

- `HandoffRequest` (public_class, line 11) — via `dataclass(frozen=True)`
- `handoff_for_linkedin_event` (public_function, line 34)

## Classes

- `HandoffRequest` (line 11)
  - methods: `render`

## Functions

- `handoff_for_linkedin_event(event: LinkedInEvent, *, job_title: str='', company: str='')` (line 34)

## Imports (first-party)

- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

