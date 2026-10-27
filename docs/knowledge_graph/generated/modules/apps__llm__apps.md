---
kind: source-module
source_path: apps/llm/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: llm
language: python
extraction: exact
sha256: 35b05a5f9aec9d5f0e24d232f8c958aa7404fb96a24bc02d23118414480bae78
---

# apps/llm/apps.py

Generated structural note. Source file is authoritative: `apps/llm/apps.py` (sha256 `35b05a5f9aec9d5f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/llm/apps.py` |
| Subsystem | `llm` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 143 bytes |
| Source sha256 | `35b05a5f9aec9d5f0e24d232f8c958aa7404fb96a24bc02d23118414480bae78` |

## Entry points

- `LlmConfig` (public_class, line 4)
- `llm` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `LlmConfig` (line 4) — inherits AppConfig

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

