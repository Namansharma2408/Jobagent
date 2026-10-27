---
kind: source-module
source_path: supervisor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: root
language: python
extraction: exact
sha256: 804b3c71ca19628218f55d5225132a5d3bd2d27ba69e8d270094589ba7485c0a
---

# supervisor.py

> 5-Hour Continuous Jobagent Supervisor - LinkedIn Only + Outreach Runs bounded batches on LinkedIn, then switches to outreach.

Generated structural note. Source file is authoritative: `supervisor.py` (sha256 `804b3c71ca196282…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `supervisor.py` |
| Subsystem | `root` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12046 bytes |
| Source sha256 | `804b3c71ca19628218f55d5225132a5d3bd2d27ba69e8d270094589ba7485c0a` |

## Entry points

- `JobagentSupervisor` (public_class, line 15)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `JobagentSupervisor` (line 15)
  - methods: `__init__`, `_signal_handler`, `_time_remaining`, `_should_continue`, `_clear_outreach_queue`, `_run_linkedin_batch`, `_parse_batch_output`, `_cooldown`, `run`, `_print_final_report`, `_run_outreach`

## Functions

- None.

## Imports (first-party)

- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

