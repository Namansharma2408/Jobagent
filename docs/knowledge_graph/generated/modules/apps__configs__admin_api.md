---
kind: source-module
source_path: apps/configs/admin_api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: 37b9b3947580d77bf729ef2cfc5adbbc508ac6f86fd7a5d569f8c27d91ee34bb
---

# apps/configs/admin_api.py

> Admin API endpoints for dashboard overview.

Generated structural note. Source file is authoritative: `apps/configs/admin_api.py` (sha256 `37b9b3947580d77b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/admin_api.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11330 bytes |
| Source sha256 | `37b9b3947580d77bf729ef2cfc5adbbc508ac6f86fd7a5d569f8c27d91ee34bb` |

## Entry points

- `AdminOverviewView` (public_class, line 18)
- `AdminRecentRunsView` (public_class, line 61)
- `AdminDiscoveryOverviewView` (public_class, line 105)
- `AdminDiscoveryRunsView` (public_class, line 149)
- `AdminApplicationReviewView` (public_class, line 174)
- `AdminApproveApplicationView` (public_class, line 210)
- `AdminRetryApplicationView` (public_class, line 249)

## Classes

- `AdminOverviewView` (line 18) — inherits View — API endpoint for admin dashboard overview.
  - methods: `get`
- `AdminRecentRunsView` (line 61) — inherits View — API endpoint for recent runs.
  - methods: `get`
- `AdminDiscoveryOverviewView` (line 105) — inherits View — Discovery inventory, source health, and latest runs.
  - methods: `get`
- `AdminDiscoveryRunsView` (line 149) — inherits View — Recent discovery runs with counters.
  - methods: `get`
- `AdminApplicationReviewView` (line 174) — inherits View — Jobs needing operator review, approval, or retry.
  - methods: `get`
- `AdminApproveApplicationView` (line 210) — inherits View — Record explicit per-job submission approval.
  - methods: `post`, `get`
- `AdminRetryApplicationView` (line 249) — inherits View — Retry an eligible failed job by returning it to QUEUED.
  - methods: `post`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `static_import`
- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`
- apps/discovery/__init__.py — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

