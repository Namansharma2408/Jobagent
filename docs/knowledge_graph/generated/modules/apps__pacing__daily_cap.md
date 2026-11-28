---
kind: source-module
source_path: apps/pacing/daily_cap.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 9eca37e56d22c4082bf9b90bfa62bf667761c00c3cdbd7de1297f4e33581152a
---

# apps/pacing/daily_cap.py

> Self-adjusting daily submission cap per board. LinkedIn does not publish its Easy Apply daily limit. The cap finds it from observation instead: * each day starts with ``cap`` submissions allowed; * when the board shows its daily-limit message, the count reached that day is an upper bound (``limit_seen``) and the run stops; * the next day's cap is ``target_share`` (80%) of the lowest limit seen; *…

Generated structural note. Source file is authoritative: `apps/pacing/daily_cap.py` (sha256 `9eca37e56d22c408…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/daily_cap.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5500 bytes |
| Source sha256 | `9eca37e56d22c4082bf9b90bfa62bf667761c00c3cdbd7de1297f4e33581152a` |

## Entry points

- `load_settings` (public_function, line 38)
- `DailyCap` (public_class, line 54) — via `dataclass`

## Classes

- `DailyCap` (line 54)
  - methods: `load`, `_roll_over`, `_save`, `enabled`, `cap`, `count`, `remaining`, `record_submission`, `record_limit_hit`, `describe`

## Functions

- `load_settings(board: str, path: Path | None=None)` (line 38)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[tests__test_daily_cap|tests/test_daily_cap.py]] — evidence: `static_import`

## Related tests

- [[tests__test_daily_cap|tests/test_daily_cap.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `JOBAGENT_AUTOMATION_CONFIG`

Config/data paths:
- `config/automation.yaml`
- `data/daily_caps.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

