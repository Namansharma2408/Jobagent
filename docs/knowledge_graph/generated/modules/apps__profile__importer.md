---
kind: source-module
source_path: apps/profile/importer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 31bdaf8898157a67ca79e9915d1e73475499f3035b483e9bcd3a44b4efd56504
---

# apps/profile/importer.py

> Safe import/reconcile of file facts into canonical DB facts. Modes: audit (read-only scan), dry_run (preview, no writes), apply (transactional, idempotent), verify (row counts + coverage + spot checks).

Generated structural note. Source file is authoritative: `apps/profile/importer.py` (sha256 `31bdaf8898157a67…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/importer.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11554 bytes |
| Source sha256 | `31bdaf8898157a67ca79e9915d1e73475499f3035b483e9bcd3a44b4efd56504` |

## Entry points

- `flatten_profile` (public_function, line 69)
- `reconcile_candidates` (public_function, line 110)
- `load_candidates` (public_function, line 157)
- `apply_candidates` (public_function, line 199) — via `transaction.atomic`

## Classes

- None.

## Functions

- `_is_secret_key(key: str)` (line 47)
- `_infer_type(value: Any, declared: str | None)` (line 52)
- `flatten_profile(profile: dict)` (line 69) — Flatten nested profile.json into canonical-key candidates.
- `_norm(value: Any)` (line 103)
- `reconcile_candidates(candidates: list[dict], applicant_id: str=DEFAULT_APPLICANT)` (line 110) — Compare candidates against DB. No writes. Returns preview report.
- `load_candidates(profile_path: Path, facts_path: Path, knowledge_path: Path)` (line 157)
- `apply_candidates(candidates: list[dict], applicant_id: str=DEFAULT_APPLICANT, changed_by: str='import')` (line 199)

## Imports (first-party)

- [[apps__profile__aliases|apps/profile/aliases.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[apps__profile__validation|apps/profile/validation.py]] — evidence: `static_import`

## Dependents

- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__profile__management__commands__profile_facts|apps/profile/management/commands/profile_facts.py]] — evidence: `static_import`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `static_import`

## Related tests

- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/facts.json`
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

