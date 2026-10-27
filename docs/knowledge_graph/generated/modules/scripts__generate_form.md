---
kind: source-module
source_path: scripts/generate_form.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 9655df242bfca6a6907e479ccb929d4737dfaedc808f6c143e7586fcbd0622fc
---

# scripts/generate_form.py

Generated structural note. Source file is authoritative: `scripts/generate_form.py` (sha256 `9655df242bfca6a6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/generate_form.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 19483 bytes |
| Source sha256 | `9655df242bfca6a6907e479ccb929d4737dfaedc808f6c143e7586fcbd0622fc` |

## Entry points

- `MistralClient` (public_class, line 32)
- `extract_json` (public_function, line 107)
- `build_prompt` (public_function, line 179)
- `validate_fixture` (public_function, line 403)
- `build_repair_prompt` (public_function, line 512)
- `generate_fixture` (public_function, line 570)
- `difficulty_for` (public_function, line 658)
- `main` (public_function, line 686)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `MistralClient` (line 32) — Small isolated wrapper around the Mistral API. If you later change Mistral -> OpenRouter -> Ollama, only this class needs to change.
  - methods: `__init__`, `generate`

## Functions

- `extract_json(text: str)` (line 107) — Extract JSON even if the model surrounds it with markdown fences.
- `build_prompt(index: int, difficulty: str, seed: int)` (line 179)
- `validate_fixture(fixture: dict)` (line 403)
- `build_repair_prompt(fixture: dict, errors: list[str])` (line 512)
- `generate_fixture(client: MistralClient, index: int, difficulty: str, seed: int, retries: int=3)` (line 570)
- `difficulty_for(index: int)` (line 658)
- `main()` (line 686)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

