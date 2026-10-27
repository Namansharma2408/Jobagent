---
kind: source-module
source_path: apps/profile/adapter.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 076cae0561d0c8acf7022cfa6cc77919b96f8b63a894e0209c5c8449592a5065
---

# apps/profile/adapter.py

> Adapter: reconstruct legacy profile-dict views from canonical DB facts. Transitional helper so call sites that still pass ``profile: dict`` around resolve the same canonical values. New code should call the fact service directly. No hardcoded paths; uses Django settings database.

Generated structural note. Source file is authoritative: `apps/profile/adapter.py` (sha256 `076cae0561d0c8ac…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/adapter.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2366 bytes |
| Source sha256 | `076cae0561d0c8acf7022cfa6cc77919b96f8b63a894e0209c5c8449592a5065` |

## Entry points

- `profile_dict_from_db` (public_function, line 43)
- `overlay_canonical` (public_function, line 53)

## Classes

- None.

## Functions

- `profile_dict_from_db(applicant_id: str='default')` (line 43)
- `overlay_canonical(profile: dict[str, Any], applicant_id: str='default')` (line 53) — Return profile dict with canonical DB values winning over file values.

## Imports (first-party)

- [[apps__profile__models|apps/profile/models.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

