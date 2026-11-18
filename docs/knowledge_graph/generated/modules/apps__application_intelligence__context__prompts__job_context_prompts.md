---
kind: source-module
source_path: apps/application_intelligence/context/prompts/job_context_prompts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 981fdd0d97ff200dbc94efa57c3deff0b6b332b5b1fe3afeaec2df778a38f2bb
---

# apps/application_intelligence/context/prompts/job_context_prompts.py

> LLM Prompts for Job Intelligence Engine - Context Extraction. These prompts are used by the LLM fallback extractor for fields that deterministic extraction cannot reliably capture.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/prompts/job_context_prompts.py` (sha256 `981fdd0d97ff200d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/prompts/job_context_prompts.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7747 bytes |
| Source sha256 | `981fdd0d97ff200dbc94efa57c3deff0b6b332b5b1fe3afeaec2df778a38f2bb` |

## Entry points

- `build_gap_filling_prompt` (public_function, line 181)
- `get_system_prompt` (public_function, line 204)
- `get_prompt` (public_function, line 224)

## Classes

- None.

## Functions

- `build_gap_filling_prompt(job_text: str, gaps: list[str])` (line 181) — Build a gap-filling prompt for the LLM.
- `get_system_prompt()` (line 204) — Get the system prompt for job context extraction.
- `get_prompt(field_name: str)` (line 224) — Get a specific prompt by field name.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

