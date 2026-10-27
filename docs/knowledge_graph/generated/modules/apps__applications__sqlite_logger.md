---
kind: source-module
source_path: apps/applications/sqlite_logger.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 63ac6b800b7e64d87b72c3dd6900565109e2ae0fec1a458e9f30ef0a18615163
---

# apps/applications/sqlite_logger.py

Generated structural note. Source file is authoritative: `apps/applications/sqlite_logger.py` (sha256 `63ac6b800b7e64d8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/sqlite_logger.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 27198 bytes |
| Source sha256 | `63ac6b800b7e64d87b72c3dd6900565109e2ae0fec1a458e9f30ef0a18615163` |

## Entry points

- `SQLiteAppliedJobsLogger` (public_class, line 17)
- `AppliedJobsLogger` (public_class, line 603)

## Classes

- `SQLiteAppliedJobsLogger` (line 17) — SQLite-backed logger for applied jobs with full tracking.
  - methods: `__init__`, `_init_db`, `_canonical_url`, `_identity_fingerprint`, `claim`, `mark_processing`, `ever_seen`, `already_processed`, `was_applied_successfully`, `get_job_status`, `record`, `update_observed_fields`, `stats`, `get_all_jobs`, `get_jobs_by_status`, `applied_today_count`, `migrate_from_json`
- `AppliedJobsLogger` (line 603) — Backward-compatible wrapper using SQLite backend.
  - methods: `__init__`, `_ensure_migrated`, `already_processed`, `claim`, `mark_processing`, `ever_seen`, `get_job_status`, `get_jobs_by_status`, `record`, `update_observed_fields`, `stats`, `applied_today_count`

## Functions

- None.

## Data model

- SQL table `applied_jobs_tracking` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__collect_form_data|scripts/collect_form_data.py]] — evidence: `static_import`
- [[scripts__migrate_applied_jobs|scripts/migrate_applied_jobs.py]] — evidence: `static_import`
- [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `static_import`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `test_reference`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

