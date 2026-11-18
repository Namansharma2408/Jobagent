---
kind: source-module
source_path: apps/outreach/discovery/cli.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: fdffc605b7772212f2374b95a700ccda0c51352848d713a585ef516276228830
---

# apps/outreach/discovery/cli.py

> Command line interface of the hiring decision-maker discovery worker. :: python -m apps.outreach.discovery --help python -m apps.outreach.discovery --target 2000 --headless --resume python -m apps.outreach.discovery --status python -m apps.outreach.discovery --output data/discovery/qualified.csv The command is **discovery only**. It never sends a message, never requests a connection and never cha…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/cli.py` (sha256 `fdffc605b7772212…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/cli.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11848 bytes |
| Source sha256 | `fdffc605b7772212f2374b95a700ccda0c51352848d713a585ef516276228830` |

## Entry points

- `build_parser` (public_function, line 44)
- `export_qualified` (public_function, line 162)
- `print_status` (public_function, line 214)
- `main` (public_function, line 222)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `build_parser()` (line 44)
- `_setup_django()` (line 155)
- `export_qualified(path: str | Path, *, target_categories=None)` (line 162) — Write the qualified profiles to a CSV file.
- `print_status(stream=sys.stdout)` (line 214)
- `main(argv: list[str] | None=None)` (line 222)

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__outreach__discovery__config|apps/outreach/discovery/config.py]] — evidence: `static_import`
- [[apps__outreach__discovery__errors|apps/outreach/discovery/errors.py]] — evidence: `static_import`
- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `static_import`
- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `static_import`
- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__discovery____main|apps/outreach/discovery/__main__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

