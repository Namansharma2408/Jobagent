---
kind: source-module
source_path: tests/conftest.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 8b0b83a5dc495ab15d029dae3d75e7dd507387785fb5c65c3223f47d1953ea3a
---

# tests/conftest.py

Generated structural note. Source file is authoritative: `tests/conftest.py` (sha256 `8b0b83a5dc495ab1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/conftest.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8156 bytes |
| Source sha256 | `8b0b83a5dc495ab15d029dae3d75e7dd507387785fb5c65c3223f47d1953ea3a` |

## Entry points

- `pytest_configure` (public_function, line 28)
- `django_db_setup` (public_function, line 38) — via `pytest.fixture(scope='session')`
- `django_models` (public_function, line 111) — via `pytest.fixture()`
- `pytest_collection_modifyitems` (public_function, line 246)

## Classes

- None.

## Functions

- `_ensure_production_legacy_tables()` (line 13) — Idempotently create any legacy tables missing from data/jobagent.db. SQLAlchemy only materialized the question-bank tables there so far; ``create_all`` is additive (checkfirst=True), so this never re…
- `pytest_configure(config)` (line 28)
- `django_db_setup(django_db_setup, django_db_blocker)` (line 38) — Create the unmanaged legacy tables on the test DB, once per session. DDL must happen outside the per-test atomic block (SQLite's schema editor cannot run inside a transaction), so this hooks pytest-d…
- `_disable_indeed_authorization_in_tests(monkeypatch)` (line 62) — Keep live Indeed browser access and submission disabled by default. Tests that specifically exercise authorized behavior may explicitly override these variables with monkeypatch.setenv().
- `_isolated_approval_ledger(tmp_path_factory, monkeypatch, request)` (line 73) — Keep every test away from the operator's real approval ledger. ``data/review_approvals.jsonl`` is a safety artifact: an approval in it authorises a real submission. A test that writes there can there…
- `_ledger_digest(path: Path)` (line 102) — Content digest of a ledger file (empty string when absent).
- `django_models()` (line 111) — Expose the unmanaged model list to individual tests. Returns a callable that returns the model list when invoked. This avoids importing Django models at fixture setup time.
- `_disable_remote_only_gate(monkeypatch)` (line 125) — Disable the production remote-only filter for fake test jobs. Fake jobs across the suite often have no remote signals. The production remote-only gate would reject those jobs, making unrelated tests…
- `pytest_collection_modifyitems(config, items)` (line 246)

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

