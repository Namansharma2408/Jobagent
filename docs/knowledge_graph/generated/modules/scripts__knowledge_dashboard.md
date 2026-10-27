---
kind: source-module
source_path: scripts/knowledge_dashboard.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 820c4d91ff7c7353de56e24f3c8fb584190423a89ccdb8d62d0dec8c50615da6
---

# scripts/knowledge_dashboard.py

Generated structural note. Source file is authoritative: `scripts/knowledge_dashboard.py` (sha256 `820c4d91ff7c7353…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/knowledge_dashboard.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 12057 bytes |
| Source sha256 | `820c4d91ff7c7353de56e24f3c8fb584190423a89ccdb8d62d0dec8c50615da6` |

## Entry points

- `get_connection` (public_function, line 21)
- `query` (public_function, line 27)
- `execute` (public_function, line 32)
- `scalar` (public_function, line 38)
- `priority` (public_function, line 43)

## Classes

- None.

## Functions

- `get_connection()` (line 21)
- `query(sql: str, params=())` (line 27)
- `execute(sql: str, params=())` (line 32)
- `scalar(sql: str, params=())` (line 38)
- `priority(row)` (line 43)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

