---
kind: source-module
source_path: apps/leadgen/acquisition.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: ec235f11ed628c91a25fb87f9a1b3ba7b4eff4389be7613714f51b9cab35ba1c
---

# apps/leadgen/acquisition.py

> The acquisition pipeline: bounded, resumable, auditable collection. The pipeline is the only path that turns provider data into database rows. It is deliberately explicit about every step, because a run that cannot explain itself is indistinguishable from a run that silently did nothing: 1. create (or resume) a discovery job; 2. record the source, the query, the geography, the persona and the com…

Generated structural note. Source file is authoritative: `apps/leadgen/acquisition.py` (sha256 `ec235f11ed628c91…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/acquisition.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 42036 bytes |
| Source sha256 | `ec235f11ed628c91a25fb87f9a1b3ba7b4eff4389be7613714f51b9cab35ba1c` |

## Entry points

- `AcquisitionBudget` (public_class, line 85) — via `dataclass`
- `AcquisitionResult` (public_class, line 110) — via `dataclass`
- `BudgetExhausted` (public_class, line 164)
- `eligible_count` (public_function, line 168)
- `check_database_integrity` (public_function, line 181)
- `run_company_stage` (public_function, line 332)
- `run_people_stage` (public_function, line 534)
- `run_enrichment_stage` (public_function, line 745)
- `run_company_enrichment_stage` (public_function, line 880)
- `build_people_plan` (public_function, line 1002)
- `build_company_plan` (public_function, line 1093)
- `review_queue_size` (public_function, line 1125)
- `provenance_count` (public_function, line 1130)

## Classes

- `AcquisitionBudget` (line 85) — Hard limits for a single acquisition run.
  - methods: `as_dict`
- `AcquisitionResult` (line 110) — What one acquisition run actually did.
  - methods: `as_dict`
- `BudgetExhausted` (line 164) — inherits Exception — Raised internally when a budget limit is reached.

## Functions

- `eligible_count(config: LeadgenConfig)` (line 168) — Number of unique contacts that pass every hard eligibility gate.
- `_deadline_exceeded(started: float, budget: AcquisitionBudget)` (line 175)
- `check_database_integrity()` (line 181) — Check the database after a batch. Uses SQLite's ``quick_check`` (a fast structural check) and the foreign-key check. A failure is reported, never swallowed.
- `_record_ledger(ledger: DiscoveryLedgerEntry, *, status: str, result: AcquisitionResult, checkpoint: dict | None=None, errors: list[str] | None=None, duration_ms: int=0, counters: dict[str, int] | None=None, metrics: dict[str, int] | None=None)` (line 207) — Write one execution to the ledger. ``counters`` holds the numbers of **this** execution. Without it the run totals are written, which are cumulative and therefore misleading in a ledger that holds on…
- `_snapshot(result: AcquisitionResult)` (line 249) — The run counters, so a per-execution delta can be computed.
- `_delta(before: dict[str, int], result: AcquisitionResult)` (line 264) — The counters of one execution (the difference to the snapshot).
- `_adapter_metrics(adapter: ContactSourceAdapter)` (line 270) — The discovery metrics the adapter published (empty when it has none).
- `_metrics_delta(before: dict[str, int], after: dict[str, int])` (line 281) — The metrics of one execution (the difference to the snapshot).
- `_company_job_record(entry: QueryPlanEntry, *, source_name: str, dialect: str, adapter: ContactSourceAdapter | None=None)` (line 294) — Register (or fetch) the job row of a company-discovery query.
- `run_company_stage(*, adapter: ContactSourceAdapter, entries: list[QueryPlanEntry], config: LeadgenConfig, budget: AcquisitionBudget | None=None, target: int=0, resume: bool=False, dry_run: bool=False)` (line 332) — Discover employers and persist them with their size evidence.
- `run_people_stage(*, adapter: ContactSourceAdapter, entries: list[QueryPlanEntry], config: LeadgenConfig, budget: AcquisitionBudget | None=None, target: int=0, resume: bool=False, dry_run: bool=False)` (line 534) — Discover people and persist them as contacts.
- `run_enrichment_stage(*, adapter: ContactSourceAdapter, config: LeadgenConfig, budget: AcquisitionBudget | None=None, limit: int | None=None, dry_run: bool=False)` (line 745) — Enrich the contacts of this source that are still incomplete. A contact needs enrichment when it has no professional profile URL or when its name came back masked. Enrichment is credit-budgeted: the…
- `run_company_enrichment_stage(*, adapter: ContactSourceAdapter, config: LeadgenConfig, budget: AcquisitionBudget | None=None, limit: int | None=None, dry_run: bool=False)` (line 880) — Fill in the employee count of the companies that have none. A contact whose employer's size is unknown is not eligible. This stage asks the provider for that one missing fact and propagates it to the…
- `build_people_plan(*, personas: list[str], countries: list[str], region_of: dict[str, str], size_bands: list[str], industries: list[str] | None=None, max_queries: int | None=None, dialect: str='plain', company_sites: list[dict] | None=None)` (line 1002) — Build the people-search plan. Two shapes are possible: ``company_sites`` One entry per company whose **own public site** is harvested for the profile links it publishes. The entry carries the company…
- `build_company_plan(*, countries: list[str], region_of: dict[str, str], size_bands: list[str], max_queries: int | None=None, dialect: str='plain')` (line 1093) — Build the company-search plan (country x size band).
- `review_queue_size()` (line 1125) — Number of open review items.
- `provenance_count()` (line 1130) — Number of stored provenance rows.

## Imports (first-party)

- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

