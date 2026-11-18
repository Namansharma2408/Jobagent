---
kind: source-module
source_path: scripts/run_form_fixtures.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: db4432b8d49bf8af4be32a3da99c93fdbbf605e3ad4af4b4d948c68699032bc3
---

# scripts/run_form_fixtures.py

Generated structural note. Source file is authoritative: `scripts/run_form_fixtures.py` (sha256 `db4432b8d49bf8af…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/run_form_fixtures.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 50418 bytes |
| Source sha256 | `db4432b8d49bf8af4be32a3da99c93fdbbf605e3ad4af4b4d948c68699032bc3` |

## Entry points

- `FormRunResult` (public_class, line 40) — via `dataclass`
- `FormLogger` (public_class, line 66)
- `visible_button` (public_function, line 137)
- `page_submitted` (public_function, line 202)
- `fixture_status_text` (public_function, line 238)
- `find_submit_control` (public_function, line 272)
- `run_single_form` (public_function, line 424)
- `run_form_task` (public_function, line 1432)
- `main` (public_function, line 1537)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `FormRunResult` (line 40)
  - methods: `__post_init__`
- `FormLogger` (line 66)
  - methods: `__init__`, `start`, `write`, `close`

## Functions

- `visible_button(page, labels: tuple[str, ...])` (line 137)
- `page_submitted(page)` (line 202)
- `fixture_status_text(page)` (line 238) — Best-effort extraction of the form's own validation/status message so failures can explain WHY navigation or submission was refused (for example 'Required fields are incomplete.').
- `find_submit_control(page)` (line 272) — Locate the active submit control using progressively broader strategies: 1. Dedicated semantic submit controls (input/button of type=submit). 2. Any clickable element whose text matches the shared su…
- `run_single_form(*, page, form_path: Path, logger: FormLogger, profile: dict, knowledge_path: str, ollama_model: str, max_passes: int, max_pages: int, screenshots_dir: Path)` (line 424)
- `run_form_task(*, form_path: Path, index: int, total: int, logs_root: Path, screenshots_dir: Path, profile: dict, knowledge_path: str, ollama_model: str, max_passes: int, max_pages: int, headless: bool)` (line 1432)
- `main()` (line 1537)

## Imports (first-party)

- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

