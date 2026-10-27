---
kind: source-module
source_path: apps/llm/llm_router.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: llm
language: python
extraction: exact
sha256: 7733f487af3f1a4c5cf4cb53622377cf56e031e056b29e73dba008d866741219
---

# apps/llm/llm_router.py

Generated structural note. Source file is authoritative: `apps/llm/llm_router.py` (sha256 `7733f487af3f1a4c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/llm/llm_router.py` |
| Subsystem | `llm` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6113 bytes |
| Source sha256 | `7733f487af3f1a4c5cf4cb53622377cf56e031e056b29e73dba008d866741219` |

## Entry points

- `SemanticDecision` (public_class, line 18)
- `LLMRouter` (public_class, line 25)

## Classes

- `SemanticDecision` (line 18) — inherits BaseModel
- `LLMRouter` (line 25) — Small-model-first semantic router. IMPORTANT: This router should only be used when deterministic logic cannot safely decide the next action.
  - methods: `__init__`, `decide`, `_call`, `_valid`

## Functions

- `_default_ollama_host()` (line 10) — Ollama host from config (OLLAMA_URL), or None for client default.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `OLLAMA_URL`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

