---
kind: source-module
source_path: apps/applications/form_ollama.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 32c6ae743f52973db5e2517c15a363e1caa71c560aac894b996704b8f4053800
---

# apps/applications/form_ollama.py

Generated structural note. Source file is authoritative: `apps/applications/form_ollama.py` (sha256 `32c6ae743f52973d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/form_ollama.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4725 bytes |
| Source sha256 | `32c6ae743f52973db5e2517c15a363e1caa71c560aac894b996704b8f4053800` |

## Entry points

- `OllamaFormResolver` (public_class, line 11)

## Classes

- `OllamaFormResolver` (line 11) — Minimal Ollama fallback. Ollama is NOT allowed to choose browser actions. It only proposes an answer to one unresolved field.
  - methods: `__init__`, `_prompt`, `resolve`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__form_parser|apps/applications/form_parser.py]] — evidence: `static_import`
- [[apps__applications__form_validator|apps/applications/form_validator.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__form|apps/applications/form.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

