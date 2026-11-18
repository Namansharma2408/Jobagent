---
kind: source-module
source_path: manage.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: root
language: python
extraction: exact
sha256: 0a9afad7a17db29748e0e3305a3ddfc95549365735d0e69fa5b6ffe74ececa2e
---

# manage.py

> Django's command-line utility for administrative tasks. Django command names use underscores. For convenience the hyphenated spelling of a command is accepted as well (``configure-sources`` runs ``configure_sources``). The translation happens here, before Django resolves the command, so no duplicate command modules are needed.

Generated structural note. Source file is authoritative: `manage.py` (sha256 `0a9afad7a17db297…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `manage.py` |
| Subsystem | `root` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1868 bytes |
| Source sha256 | `0a9afad7a17db29748e0e3305a3ddfc95549365735d0e69fa5b6ffe74ececa2e` |

## Entry points

- `normalize_argv` (public_function, line 32)
- `main` (public_function, line 40)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `normalize_argv(argv: list[str])` (line 32) — Translate a hyphenated command name into its underscore form.
- `main()` (line 40)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]] — evidence: `name_heuristic`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

