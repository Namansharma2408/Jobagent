---
kind: source-module
source_path: tests/django_db_fixture.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 61df030699bcceb709bf373d1e800ce19b63386406fd62f8477d2f82a24fa01d
---

# tests/django_db_fixture.py

> Test-database helpers for the Django ORM models. The JobAgent domain models are ``managed = False`` (they mirror the legacy SQLAlchemy schema in ``data/jobagent.db``), so pytest-django's migrate-based test database does not create them. The ``django_models`` fixture (defined in ``conftest.py`` so pytest can discover it) uses the model list below to create the twelve legacy tables directly on the…

Generated structural note. Source file is authoritative: `tests/django_db_fixture.py` (sha256 `61df030699bcceb7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/django_db_fixture.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1568 bytes |
| Source sha256 | `61df030699bcceb709bf373d1e800ce19b63386406fd62f8477d2f82a24fa01d` |

## Entry points

- `get_unmanaged_models` (public_function, line 15)
- `ALL_UNMANAGED_MODELS` (public_function, line 48)

## Classes

- None.

## Functions

- `get_unmanaged_models()` (line 15) — Lazy import of unmanaged models to avoid AppRegistryNotReady errors.
- `ALL_UNMANAGED_MODELS()` (line 48)

## Imports (first-party)

- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`
- [[apps__graph__models|apps/graph/models.py]] — evidence: `static_import`
- [[apps__observability__models|apps/observability/models.py]] — evidence: `static_import`
- [[apps__questions__models|apps/questions/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

