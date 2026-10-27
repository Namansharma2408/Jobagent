---
kind: source-module
source_path: apps/knowledge/resolution/llm_resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 27b25362340662beffc69db103bbe91a9710a3252955d604bcbfc7bcc5beb1c8
---

# apps/knowledge/resolution/llm_resolver.py

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/llm_resolver.py` (sha256 `27b25362340662be…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/llm_resolver.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10251 bytes |
| Source sha256 | `27b25362340662beffc69db103bbe91a9710a3252955d604bcbfc7bcc5beb1c8` |

## Entry points

- `LLMResolution` (public_class, line 13) — via `dataclass`
- `RateLimitedError` (public_class, line 22)
- `LLMResolver` (public_class, line 26)

## Classes

- `LLMResolution` (line 13)
- `RateLimitedError` (line 22) — inherits Exception
- `LLMResolver` (line 26) — Mistral-first LLM resolver with Ollama fallback. Mistral: Primary provider. Ollama: Fallback only when Mistral is unavailable/rate-limited. The resolver receives only the semantic candidates relevant…
  - methods: `__init__`, `resolve`, `_mistral`, `_ollama`, `_build_prompt`, `_parse_json`, `_result`, `_is_rate_limit`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__resolution__resolution_service|apps/knowledge/resolution/resolution_service.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `MISTRAL_API_KEY`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

