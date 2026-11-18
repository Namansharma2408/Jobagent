---
kind: source-module
source_path: apps/email_discovery/processing/checkpoint.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 5cee91f35bff9a96db7b8d82262bbada9259971250aae0d30939451cbb0dfc08
---

# apps/email_discovery/processing/checkpoint.py

> Checkpoint utilities for resumable batch processing.

Generated structural note. Source file is authoritative: `apps/email_discovery/processing/checkpoint.py` (sha256 `5cee91f35bff9a96…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/processing/checkpoint.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1174 bytes |
| Source sha256 | `5cee91f35bff9a96db7b8d82262bbada9259971250aae0d30939451cbb0dfc08` |

## Entry points

- `save_checkpoint` (public_function, line 8)
- `load_checkpoint` (public_function, line 25)
- `get_resume_index` (public_function, line 30)
- `clear_checkpoint` (public_function, line 36)

## Classes

- None.

## Functions

- `save_checkpoint(run: EmailDiscoveryRun, last_processed_index: int, contacts_processed: int, provider_states: dict | None=None)` (line 8) — Save checkpoint for a discovery run.
- `load_checkpoint(run: EmailDiscoveryRun)` (line 25) — Load checkpoint from a discovery run.
- `get_resume_index(run: EmailDiscoveryRun)` (line 30) — Get the index to resume from.
- `clear_checkpoint(run: EmailDiscoveryRun)` (line 36) — Clear checkpoint for a run.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__processing__init|apps/email_discovery/processing/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

