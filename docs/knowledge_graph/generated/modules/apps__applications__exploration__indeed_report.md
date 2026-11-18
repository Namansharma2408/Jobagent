---
kind: source-module
source_path: apps/applications/exploration/indeed_report.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: c79ebbb9a3eeb23bc714fbe37ac3e5595f6c81cac5b33580873eecccc589b196
---

# apps/applications/exploration/indeed_report.py

> Report writers for the Indeed application exploration. Turns the per-job exploration results into the artefacts the exploration contract asks for: * ``run_summary.json`` — the run's shape and its headline numbers. * ``job_results.jsonl`` — one row per explored job. * ``field_inventory.jsonl`` — one row per observed field. * ``question_mapping_report.json`` — the ontology/answer coverage. * ``brow…

Generated structural note. Source file is authoritative: `apps/applications/exploration/indeed_report.py` (sha256 `c79ebbb9a3eeb23b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/indeed_report.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18732 bytes |
| Source sha256 | `c79ebbb9a3eeb23bc714fbe37ac3e5595f6c81cac5b33580873eecccc589b196` |

## Entry points

- `collect` (public_function, line 79)
- `build_question_mapping_report` (public_function, line 132)
- `build_source_coverage` (public_function, line 182)
- `build_failure_analysis` (public_function, line 238)
- `write_readiness_csv` (public_function, line 446)
- `write_readiness_xlsx` (public_function, line 457)
- `write_reports` (public_function, line 487)

## Classes

- None.

## Functions

- `_write_json(path: Path, payload: Any)` (line 62)
- `_write_jsonl(path: Path, rows: list[Any])` (line 69)
- `collect(results: list[dict[str, Any]])` (line 79) — Split the per-job results into the flat artefact collections.
- `build_question_mapping_report(findings: list[dict[str, Any]])` (line 132) — How well the ontology and the answer sources cover the fields.
- `build_source_coverage(results: list[dict[str, Any]])` (line 182) — What was reached, and what was not reached (and why).
- `build_failure_analysis(results: list[dict[str, Any]], collections: dict[str, list[dict[str, Any]]])` (line 238) — The aggregated root-cause analysis (markdown).
- `write_readiness_csv(results: list[dict[str, Any]], path: Path)` (line 446) — The per-job readiness table as CSV.
- `write_readiness_xlsx(results: list[dict[str, Any]], path: Path)` (line 457) — The per-job readiness table as XLSX. Returns False when unavailable.
- `write_reports(*, results: list[dict[str, Any]], run_meta: dict[str, Any], out_dir: Path)` (line 487) — Write every artefact and return a summary of what was written.

## Imports (first-party)

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

