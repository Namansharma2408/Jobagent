---
kind: source-module
source_path: apps/observability/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 17075622fe393b0a6f7168fe1af531838e469d5295edb517ef58e92a57306c97
---

# apps/observability/__init__.py

> Observability package for LinkedIn automation system.

Generated structural note. Source file is authoritative: `apps/observability/__init__.py` (sha256 `17075622fe393b0a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/__init__.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2919 bytes |
| Source sha256 | `17075622fe393b0a6f7168fe1af531838e469d5295edb517ef58e92a57306c97` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__observability__buffer|apps/observability/buffer.py]] — evidence: `static_import`
- [[apps__observability__context|apps/observability/context.py]] — evidence: `static_import`
- [[apps__observability__events|apps/observability/events.py]] — evidence: `static_import`
- [[apps__observability__health|apps/observability/health.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `static_import`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

