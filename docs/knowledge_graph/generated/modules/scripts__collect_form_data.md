---
kind: source-module
source_path: scripts/collect_form_data.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 301b3b9b97afb464271cbe44a7c8df0b9f1addcea7482f36260ea0cccf334396
---

# scripts/collect_form_data.py

> Collect LinkedIn Easy Apply form data without submitting applications. The script uses the existing application/search/form stack and only adds instrumentation around it. It does NOT modify core application code. Output: data/form_collection.json Structured job + question + resolution data. data/form_collection_logs/ Raw stdout/stderr for every inspected job. Important: auto_submit is ALWAYS Fals…

Generated structural note. Source file is authoritative: `scripts/collect_form_data.py` (sha256 `301b3b9b97afb464…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/collect_form_data.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 24168 bytes |
| Source sha256 | `301b3b9b97afb464271cbe44a7c8df0b9f1addcea7482f36260ea0cccf334396` |

## Entry points

- `Tee` (public_class, line 52)
- `now` (public_function, line 81)
- `load_json` (public_function, line 85)
- `safe` (public_function, line 97)
- `field_info` (public_function, line 132)
- `resolution_info` (public_function, line 186)
- `atomic_write` (public_function, line 207)
- `load_collection` (public_function, line 222)
- `make_record` (public_function, line 258)
- `instrument_agent` (public_function, line 294)
- `parse_args` (public_function, line 454)
- `main` (public_function, line 515)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `Tee` (line 52) — Send output to both terminal and a file.
  - methods: `__init__`, `write`, `flush`, `isatty`

## Functions

- `now()` (line 81)
- `load_json(path: Path)` (line 85)
- `safe(value: Any)` (line 97) — Convert project objects/enums/dataclasses into JSON-safe values.
- `field_info(field: Any)` (line 132) — Capture the FormField without assuming one exact FormField schema. This keeps the collector compatible with the project's evolving models.
- `resolution_info(resolution: Any)` (line 186)
- `atomic_write(path: Path, data: Any)` (line 207)
- `load_collection(path: Path)` (line 222)
- `make_record(job: Any, index: int)` (line 258)
- `instrument_agent(agent: Any, record: dict[str, Any])` (line 294) — Instrument the existing FormEngine. We do not alter core/forms/*.py. DynamicFormRunner._resolve() is the ideal observation point because it returns the final resolution after the normal resolver/fall…
- `parse_args()` (line 454)
- `main()` (line 515)

## Imports (first-party)

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`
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

