---
kind: source-module
source_path: apps/applications/exploration/artifacts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 80ac2944dda00856cc85227df04081214f8af52808f04f5be3e64e86a9d02155
---

# apps/applications/exploration/artifacts.py

> Deterministic artifact layout writer + timeline logger.

Generated structural note. Source file is authoritative: `apps/applications/exploration/artifacts.py` (sha256 `80ac2944dda00856…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/artifacts.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1268 bytes |
| Source sha256 | `80ac2944dda00856cc85227df04081214f8af52808f04f5be3e64e86a9d02155` |

## Entry points

- `Timeline` (public_class, line 11)
- `ensure_job_dir` (public_function, line 28)
- `write_json` (public_function, line 35)
- `write_jsonl` (public_function, line 40)

## Classes

- `Timeline` (line 11)
  - methods: `__init__`, `log`, `to_jsonl`

## Functions

- `ensure_job_dir(root: Path, provider: str, job_id: int)` (line 28)
- `write_json(path: Path, payload: Any)` (line 35)
- `write_jsonl(path: Path, rows: list[Any], *, cap: int=5000)` (line 40)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

