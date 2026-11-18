---
kind: source-module
source_path: apps/outreach/discovery/store.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 1c6b6de1936b4892fb65122247f6946342749d6d10c170757bc8ee7607ece566
---

# apps/outreach/discovery/store.py

> Persistence of discovered profiles. The discovery worker stores everything in the **existing** lead generation database (``apps.leadgen``): no second store is created. * ``Contact`` - one row per person, keyed by the canonical profile URL (the leadgen dedup hierarchy merges a new sighting into the existing row instead of creating a duplicate); * ``ContactSourceRecord`` - the provenance of every s…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/store.py` (sha256 `1c6b6de1936b4892…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/store.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10926 bytes |
| Source sha256 | `1c6b6de1936b4892fb65122247f6946342749d6d10c170757bc8ee7607ece566` |

## Entry points

- `PersistResult` (public_class, line 65) — via `dataclass`
- `persona_for` (public_function, line 77)
- `build_raw_record` (public_function, line 104)
- `upsert_candidate` (public_function, line 126)
- `register_query` (public_function, line 162)
- `record_ledger` (public_function, line 190)
- `update_query` (public_function, line 226)
- `queue_review` (public_function, line 258)
- `known_profile_urls` (public_function, line 268)
- `count_qualified` (public_function, line 278)
- `metrics_snapshot` (public_function, line 290)

## Classes

- `PersistResult` (line 65) — The outcome of persisting one batch.

## Functions

- `persona_for(classification: RoleClassification)` (line 77) — The leadgen persona of a discovery classification.
- `_source_record_id(candidate)` (line 87) — A stable source record id for a candidate.
- `build_raw_record(candidate, *, source_name: str, permission_basis: str)` (line 104) — Convert a parsed candidate into a leadgen raw record.
- `upsert_candidate(candidate, *, classification: RoleClassification, score: ScoreResult, source_name: str, permission_basis: str='public_web', query_text: str='')` (line 126) — Store one candidate; returns ``(contact, created)``.
- `register_query(*, source_name: str, query_text: str, role_category: str='', country: str='', industry: str='', filters: dict | None=None)` (line 162) — Create (or fetch) the registry row of a planned query.
- `record_ledger(*, query: SearchQueryRecord | None, source_name: str, status: str, started_at: datetime, duration_ms: int=0, records_returned: int=0, new_records: int=0, duplicate_records: int=0, review_records: int=0, errors: list[str] | None=None, error_category: str='', checkpoint: dict | None=None, metrics: dict | None=None, rate_limited: bool=False)` (line 190) — Write one execution to the ledger.
- `update_query(query: SearchQueryRecord, *, status: str | None=None, error_category: str | None=None, notes: str | None=None, checkpoint: dict | None=None, counters: dict | None=None, last_run_at: datetime | None=None)` (line 226) — Update the registry row of a query after an execution.
- `queue_review(contact: Contact, reason: str, detail: str='')` (line 258) — Queue a contact for manual review (idempotent per reason).
- `known_profile_urls()` (line 268) — Every profile URL that is already stored.
- `count_qualified(target_categories: tuple[str, ...] | None=None)` (line 278) — The number of stored, qualified profiles.
- `metrics_snapshot()` (line 290) — The counters of the stored profiles (for ``--status`` and reports).

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `static_import`
- [[apps__outreach__discovery__scoring|apps/outreach/discovery/scoring.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

