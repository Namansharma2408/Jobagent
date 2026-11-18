---
kind: source-module
source_path: apps/knowledge/resolution/ollama_v2.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 62a2ed3c8dc34f34fae664e8be5dc7850da4a97eab68c69050c668a237d0020d
---

# apps/knowledge/resolution/ollama_v2.py

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/ollama_v2.py` (sha256 `62a2ed3c8dc34f34…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/ollama_v2.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 26093 bytes |
| Source sha256 | `62a2ed3c8dc34f34fae664e8be5dc7850da4a97eab68c69050c668a237d0020d` |

## Entry points

- `OllamaDecision` (public_class, line 19) — via `dataclass`
- `ValidationResult` (public_class, line 47) — via `dataclass`
- `StructuredLLMResolver` (public_class, line 54)
- `OllamaQuestionResolver` (public_class, line 636)

## Classes

- `OllamaDecision` (line 19)
- `ValidationResult` (line 47)
- `StructuredLLMResolver` (line 54) — Redesigned LLM resolver with: - Structured output contract (JSON schema) - Strict validation pipeline - Bounded retries with meaningful changes - Per-phase timing - Option-aware resolution - Contradi…
  - methods: `__init__`, `start_application`, `_check_budget`, `_record_llm_time`, `resolve`, `_single_resolve`, `_build_system_prompt`, `_call_ollama`, `_parse_response`, `_validate_answer`, `_match_option`, `_check_profile_contradiction`, `_check_knowledge_contradiction`, `_adjust_prompt_for_retry`, `_clean`
- `OllamaQuestionResolver` (line 636) — Backward-compatible wrapper for existing code.
  - methods: `__init__`, `resolve`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__context_pack|apps/forms/context_pack.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `OLLAMA_ENABLED`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

