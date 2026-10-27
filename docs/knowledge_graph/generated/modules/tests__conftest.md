---
kind: source-module
source_path: tests/conftest.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 3e51111650113f8427061d57ddc719b5a427c01efa036766f7aafdd03e608807
---

# tests/conftest.py

Generated structural note. Source file is authoritative: `tests/conftest.py` (sha256 `3e51111650113f84…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/conftest.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8823 bytes |
| Source sha256 | `3e51111650113f8427061d57ddc719b5a427c01efa036766f7aafdd03e608807` |

## Entry points

- `pytest_configure` (public_function, line 28)
- `django_db_setup` (public_function, line 38) — via `pytest.fixture(scope='session')`
- `django_models` (public_function, line 104) — via `pytest.fixture()`
- `pytest_collection_modifyitems` (public_function, line 252)

## Classes

- None.

## Functions

- `_ensure_production_legacy_tables()` (line 12) — Idempotently create any legacy tables missing from data/jobagent.db. SQLAlchemy only materialized the question-bank tables there so far; ``create_all`` is additive (checkfirst=True), so this never re…
- `pytest_configure(config)` (line 28)
- `django_db_setup(django_db_setup, django_db_blocker)` (line 38) — Create the unmanaged legacy tables on the test DB, once per session. DDL must happen outside the per-test atomic block (SQLite's schema editor cannot run inside a transaction), so this hooks pytest-d…
- `_isolated_approval_ledger(tmp_path_factory, monkeypatch, request)` (line 62) — Keep every test away from the operator's real approval ledger. ``data/review_approvals.jsonl`` is a *safety artifact*: an approval in it authorises a real submission. A test that writes there can the…
- `_ledger_digest(path: Path)` (line 95) — Content digest of a ledger file (empty string when absent).
- `django_models()` (line 104) — Expose the unmanaged model list to individual tests. Returns a callable that returns the model list when invoked. This avoids importing Django models at fixture setup time.
- `_disable_remote_only_gate(monkeypatch)` (line 117) — Fake jobs used across the suite carry no real remote signals, so the production remote-only gate (config/search_config.json: "remote_only": true) would reject every one of them. Disable the gate for…
- `pytest_collection_modifyitems(config, items)` (line 252)

## Imports (first-party)

- apps/applications/__init__.py — evidence: `static_import`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__db__engine|apps/knowledge/db/engine.py]] — evidence: `static_import`
- [[apps__knowledge__db__models|apps/knowledge/db/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

