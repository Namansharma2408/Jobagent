---
kind: source-module
source_path: apps/outreach/discovery/worker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 143af0d442f32aa90662dd9ca097eccde8770f99a17cb0ac00da13e481d0c106
---

# apps/outreach/discovery/worker.py

> The resumable discovery worker. The worker is a bounded, checkpointed loop: 1. load the plan and the persisted state; 2. pick the next eligible query (a completed query is skipped on a resume); 3. run the query against an authorized source; 4. validate, classify and score every returned candidate; 5. persist the valid records **immediately** (a crash never loses the work that was already done); 6…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/worker.py` (sha256 `143af0d442f32aa9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/worker.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 19722 bytes |
| Source sha256 | `143af0d442f32aa90662dd9ca097eccde8770f99a17cb0ac00da13e481d0c106` |

## Entry points

- `WorkerMetrics` (public_class, line 63) — via `dataclass`
- `WorkerOptions` (public_class, line 111) — via `dataclass`
- `QueryOutcome` (public_class, line 128) — via `dataclass`
- `DiscoveryWorker` (public_class, line 143)
- `reclassify_existing` (public_function, line 488)

## Classes

- `WorkerMetrics` (line 63) — The counters of a run (the ones the brief asks for).
  - methods: `as_dict`
- `WorkerOptions` (line 111) — The options of a run.
- `QueryOutcome` (line 128) — The outcome of one query.
- `DiscoveryWorker` (line 143) — The resumable discovery worker.
  - methods: `__init__`, `build_plan`, `_target`, `_known_urls`, `_classify`, `_persist_batch`, `_run_query`, `run`

## Functions

- `reclassify_existing(config: DiscoveryConfig)` (line 488) — Apply the discovery taxonomy to the profiles already stored. The stored contacts keep their data; only the role category, the score and the evidence are added. Nothing is deleted.

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__outreach__discovery__config|apps/outreach/discovery/config.py]] — evidence: `static_import`
- [[apps__outreach__discovery__errors|apps/outreach/discovery/errors.py]] — evidence: `static_import`
- [[apps__outreach__discovery__parser|apps/outreach/discovery/parser.py]] — evidence: `static_import`
- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `static_import`
- [[apps__outreach__discovery__scoring|apps/outreach/discovery/scoring.py]] — evidence: `static_import`
- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `static_import`
- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

