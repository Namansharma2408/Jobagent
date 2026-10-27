---
kind: source-module
source_path: orchestrator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: root
language: python
extraction: exact
sha256: a87e3e24093127cfee1c54cb66fc138f0c80a44c51862d6149c5c838708861e6
---

# orchestrator.py

> Top-level re-export so ``orchestrator.WellfoundBulkRun`` resolves. Canonical implementation lives in :mod:`apps.wellfound_dom.orchestrator`.

Generated structural note. Source file is authoritative: `orchestrator.py` (sha256 `a87e3e24093127cf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `orchestrator.py` |
| Subsystem | `root` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 378 bytes |
| Source sha256 | `a87e3e24093127cfee1c54cb66fc138f0c80a44c51862d6149c5c838708861e6` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

