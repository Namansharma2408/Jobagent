---
kind: source-module
source_path: scripts/knowledge_graph.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: c1b2e7dd008655ba32e51101cdc16b95acbec03bc217d0cf8855ec84dcaa452c
---

# scripts/knowledge_graph.py

> JobAgent persistent knowledge-graph indexer. Builds and validates a deterministic, offline, Obsidian-compatible Markdown knowledge graph for the whole repository. Design rules (see ``docs/knowledge_graph/ARCHITECTURE.md``): * The repository source code stays the single source of truth. This tool only *describes* structure; it never changes runtime behaviour. * Extraction uses the Python standard…

Generated structural note. Source file is authoritative: `scripts/knowledge_graph.py` (sha256 `c1b2e7dd008655ba…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/knowledge_graph.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 66970 bytes |
| Source sha256 | `c1b2e7dd008655ba32e51101cdc16b95acbec03bc217d0cf8855ec84dcaa452c` |

## Entry points

- `rel` (public_function, line 253)
- `sha256_bytes` (public_function, line 258)
- `sha256_text` (public_function, line 262)
- `sanitize_id` (public_function, line 266)
- `first_line` (public_function, line 278)
- `collapse` (public_function, line 288)
- `yaml_scalar` (public_function, line 297)
- `SymbolFacts` (public_class, line 308) — via `dataclass`
- `FileFacts` (public_class, line 338) — via `dataclass`
- `is_excluded` (public_function, line 384)
- `discover_files` (public_function, line 391)
- `subsystem_for` (public_function, line 444)
- `is_test_path` (public_function, line 457)
- `script_kind` (public_function, line 465)
- `analyse_python` (public_function, line 558)
- `analyse_approximate` (public_function, line 804)
- `Index` (public_class, line 853) — via `dataclass`
- `build_index` (public_function, line 881)
- `heuristic_tests_for` (public_function, line 951)
- `link_to` (public_function, line 974)
- `module_link` (public_function, line 988)
- `render_module_note` (public_function, line 996)
- `render_modules_index` (public_function, line 1174)
- `render_tests_index` (public_function, line 1210)
- `render_dependencies_index` (public_function, line 1255)
- `render_config_index` (public_function, line 1287)
- `render_generated_index` (public_function, line 1355)
- `render_manifest` (public_function, line 1407)
- `iter_vault_markdown` (public_function, line 1439)
- `collect_vault_notes` (public_function, line 1459)
- `validate_links` (public_function, line 1468)
- `generated_outputs` (public_function, line 1499)
- `existing_generated_outputs` (public_function, line 1523)
- `command_build` (public_function, line 1540)
- `command_check` (public_function, line 1597)
- `command_report` (public_function, line 1696)
- `command_show` (public_function, line 1796)
- `build_parser` (public_function, line 1854)
- `main` (public_function, line 1889)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `SymbolFacts` (line 308)
  - methods: `to_dict`
- `FileFacts` (line 338)
  - methods: `to_dict`
- `Index` (line 853)
  - methods: `dependents`, `tests_for`, `modules_for_test`

## Functions

- `rel(path: Path)` (line 253) — Repository-relative POSIX path.
- `sha256_bytes(data: bytes)` (line 258)
- `sha256_text(text: str)` (line 262)
- `sanitize_id(path: str)` (line 266) — Deterministic, readable note id derived from a repository path. ``apps/browser/manager.py`` -> ``apps__browser__manager``.
- `first_line(text: str | None)` (line 278)
- `collapse(text: str | None, limit: int=240)` (line 288)
- `yaml_scalar(value: str)` (line 297) — Quote a YAML scalar safely (always quoted for stability).
- `is_excluded(rel_path: str)` (line 384)
- `discover_files()` (line 391) — Return (code_files, config_files, non_code_files) repo-relative paths.
- `subsystem_for(rel_path: str)` (line 444)
- `is_test_path(rel_path: str)` (line 457)
- `script_kind(rel_path: str)` (line 465)
- `_module_package(rel_path: str)` (line 502) — Dotted package name for a module file.
- `_resolve_dotted(dotted: str)` (line 510) — Resolve a dotted module name to a repository-relative file path.
- `_resolve_relative(rel_path: str, level: int, module: str | None)` (line 524) — Resolve a relative import to a repository-relative file path.
- `_decorator_name(node: ast.expr)` (line 542)
- `_signature(node: ast.FunctionDef | ast.AsyncFunctionDef)` (line 549)
- `analyse_python(rel_path: str, source: str)` (line 558)
- `_model_info(node: ast.ClassDef, bases: list[str])` (line 743)
- `analyse_approximate(rel_path: str, source: str)` (line 804)
- `build_index()` (line 881)
- `heuristic_tests_for(index: Index, path: str)` (line 951) — Name-based test candidates (weak evidence, reported separately).
- `link_to(note_ref: str, label: str | None=None)` (line 974) — Build an Obsidian wikilink to a curated or generated index note. Curated and index notes are addressed with a **vault-root-relative path** so the link resolves no matter which file contains it. This…
- `module_link(index: Index, path: str)` (line 988) — Link to a generated module note by its unique basename.
- `render_module_note(index: Index, rel_path: str, facts: FileFacts)` (line 996)
- `render_modules_index(index: Index)` (line 1174)
- `render_tests_index(index: Index)` (line 1210)
- `render_dependencies_index(index: Index)` (line 1255)
- `render_config_index(index: Index)` (line 1287)
- `render_generated_index(index: Index)` (line 1355)
- `render_manifest(index: Index)` (line 1407)
- `iter_vault_markdown()` (line 1439) — Yield Markdown files inside the vault, pruning excluded directories.
- `collect_vault_notes()` (line 1459) — Map note basename -> list of vault-relative paths.
- `validate_links(index: Index)` (line 1468) — Return (unresolved_links, ambiguous_links).
- `generated_outputs(index: Index)` (line 1499) — Return {vault-relative output path: content} for the whole build.
- `_guard_output(rel_path: str)` (line 1516)
- `existing_generated_outputs()` (line 1523)
- `command_build(args: argparse.Namespace)` (line 1540)
- `command_check(args: argparse.Namespace)` (line 1597)
- `command_report(args: argparse.Namespace)` (line 1696)
- `command_show(args: argparse.Namespace)` (line 1796)
- `build_parser()` (line 1854)
- `main(argv: list[str] | None=None)` (line 1889)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`
- [[tests__test_graph_migration|tests/test_graph_migration.py]] — evidence: `name_heuristic`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/ats_config.json`
- `config/automation.yaml`
- `config/career_pages.txt`
- `config/people_campaign.yaml`
- `config/profile.example.json`
- `config/search_config.example.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

