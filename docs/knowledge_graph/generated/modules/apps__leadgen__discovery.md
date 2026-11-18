---
kind: source-module
source_path: apps/leadgen/discovery.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 899f444861a81c169ed34574b801ffbfa3b43b643a62b1f57dddd4c069a82277
---

# apps/leadgen/discovery.py

> Discovery runner: executes a search plan and records the ledger. The runner is the only place that talks to a source adapter. It keeps the two ledgers that make the run auditable: ``SearchQueryRecord`` the registry: what was planned, with its counters and last status; ``DiscoveryLedgerEntry`` one row per execution: counts, errors, rate-limit flag and the checkpoint used to resume an interrupted r…

Generated structural note. Source file is authoritative: `apps/leadgen/discovery.py` (sha256 `899f444861a81c16…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/discovery.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7426 bytes |
| Source sha256 | `899f444861a81c169ed34574b801ffbfa3b43b643a62b1f57dddd4c069a82277` |

## Entry points

- `RunSummary` (public_class, line 40) — via `dataclass`
- `register_query` (public_function, line 69)
- `run_search_plan` (public_function, line 96)
- `resume_state` (public_function, line 208)

## Classes

- `RunSummary` (line 40)
  - methods: `as_dict`

## Functions

- `register_query(entry: QueryPlanEntry, *, source_name: str, dialect: str='plain')` (line 69) — Create (or fetch) the registry row of a planned query.
- `run_search_plan(*, adapter: ContactSourceAdapter, entries: list[QueryPlanEntry], config: LeadgenConfig | None=None, dry_run: bool=False, resume: bool=False, limit: int | None=None, sleep: callable=time.sleep)` (line 96) — Execute the plan against one source and record the ledger.
- `resume_state(ledger_entry: DiscoveryLedgerEntry)` (line 208) — The resume state of an interrupted execution.

## Imports (first-party)

- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__generate_search_plan|apps/leadgen/management/commands/generate_search_plan.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

