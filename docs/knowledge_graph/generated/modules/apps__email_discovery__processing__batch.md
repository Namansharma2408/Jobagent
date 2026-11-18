---
kind: source-module
source_path: apps/email_discovery/processing/batch.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 9f11b685e634e3f7e6030f56debbb27b75176bd869dde82465668e3282a9d839
---

# apps/email_discovery/processing/batch.py

> Batch Processor — async, paced, resumable email discovery for multiple contacts.

Generated structural note. Source file is authoritative: `apps/email_discovery/processing/batch.py` (sha256 `9f11b685e634e3f7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/processing/batch.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10047 bytes |
| Source sha256 | `9f11b685e634e3f7e6030f56debbb27b75176bd869dde82465668e3282a9d839` |

## Entry points

- `BatchStats` (public_class, line 25) — via `dataclass`
- `BatchProcessor` (public_class, line 37)
- `run_batch_discovery` (public_function, line 219)

## Classes

- `BatchStats` (line 25)
- `BatchProcessor` (line 37) — Process multiple contacts for email discovery with pacing and checkpointing.
  - methods: `__init__`, `process_contacts`, `_process_contact`, `_deduplicate_candidates`, `shutdown`, `is_running`

## Functions

- `async run_batch_discovery(contacts: list['Contact'], config: 'EmailDiscoveryConfig' | None=None, mcp_client: 'MCPClient' | None=None, run_id: str | None=None)` (line 219) — High-level function to run batch discovery.

## Imports (first-party)

- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__init|apps/email_discovery/providers/__init__.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__processing__init|apps/email_discovery/processing/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_batch_processor|apps/email_discovery/tests/test_batch_processor.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

