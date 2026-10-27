---
kind: source-module
source_path: apps/core/constants.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: cccc457fdcfe5b5a2c26e13aec2864fed5cb0c9c2647a76039c855ba5d08cb9b
---

# apps/core/constants.py

Generated structural note. Source file is authoritative: `apps/core/constants.py` (sha256 `cccc457fdcfe5b5a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/constants.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3962 bytes |
| Source sha256 | `cccc457fdcfe5b5a2c26e13aec2864fed5cb0c9c2647a76039c855ba5d08cb9b` |

## Entry points

- `ApplicationStatus` (public_class, line 6)
- `ApplicationMethod` (public_class, line 52)
- `FailureCategory` (public_class, line 63)
- `validate_config` (public_function, line 99)

## Classes

- `ApplicationStatus` (line 6) — inherits str, Enum — Authoritative application status states.
- `ApplicationMethod` (line 52) — inherits str, Enum
- `FailureCategory` (line 63) — inherits str, Enum

## Functions

- `validate_config(config: dict)` (line 99) — Validate configuration at startup.

## Imports (first-party)

- No first-party imports detected.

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

