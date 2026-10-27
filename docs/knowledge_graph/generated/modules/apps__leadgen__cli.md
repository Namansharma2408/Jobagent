---
kind: source-module
source_path: apps/leadgen/cli.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 72ef4295af654da363c8b43d8bf52eeac189b0f47256fbcbc2c4300f23e07f3b
---

# apps/leadgen/cli.py

> Shared helpers for the leadgen management commands.

Generated structural note. Source file is authoritative: `apps/leadgen/cli.py` (sha256 `72ef4295af654da3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/cli.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1623 bytes |
| Source sha256 | `72ef4295af654da363c8b43d8bf52eeac189b0f47256fbcbc2c4300f23e07f3b` |

## Entry points

- `add_config_argument` (public_function, line 13)
- `add_limit_argument` (public_function, line 21)
- `add_dry_run_argument` (public_function, line 30)
- `get_config` (public_function, line 38)
- `split_list` (public_function, line 45)
- `ensure_output_dir` (public_function, line 52)
- `emit_json` (public_function, line 58)

## Classes

- None.

## Functions

- `add_config_argument(parser)` (line 13)
- `add_limit_argument(parser, default: int | None=None)` (line 21)
- `add_dry_run_argument(parser)` (line 30)
- `get_config(options)` (line 38)
- `split_list(value: str | None)` (line 45) — Split a comma separated option into a list of clean strings.
- `ensure_output_dir(path: str | Path)` (line 52)
- `emit_json(payload: dict, stream)` (line 58)

## Imports (first-party)

- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__management__commands__check_sources|apps/leadgen/management/commands/check_sources.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__configure_sources|apps/leadgen/management/commands/configure_sources.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__deduplicate_contacts|apps/leadgen/management/commands/deduplicate_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__export_contacts|apps/leadgen/management/commands/export_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__export_review_queue|apps/leadgen/management/commands/export_review_queue.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__generate_search_plan|apps/leadgen/management/commands/generate_search_plan.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__prepare_outreach|apps/leadgen/management/commands/prepare_outreach.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__score_contacts|apps/leadgen/management/commands/score_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__show_discovery_report|apps/leadgen/management/commands/show_discovery_report.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__source_yield_report|apps/leadgen/management/commands/source_yield_report.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__validate_contacts|apps/leadgen/management/commands/validate_contacts.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

