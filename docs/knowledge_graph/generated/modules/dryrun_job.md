---
kind: source-module
source_path: dryrun_job.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: root
language: python
extraction: exact
sha256: f1d17ec71f24388127ca5b04b3f45cb40d524e3920d7f850bd2e391550118269
---

# dryrun_job.py

> Bounded live dry-run: fill+validate one Easy Apply form, never submit.

Generated structural note. Source file is authoritative: `dryrun_job.py` (sha256 `f1d17ec71f243881…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `dryrun_job.py` |
| Subsystem | `root` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2446 bytes |
| Source sha256 | `f1d17ec71f24388127ca5b04b3f45cb40d524e3920d7f850bd2e391550118269` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

