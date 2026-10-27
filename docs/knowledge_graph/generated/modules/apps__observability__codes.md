---
kind: source-module
source_path: apps/observability/codes.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 4a5c03e02c62bc0e7329720e09445e0b8f528198289551b0770ea55f72cfb446
---

# apps/observability/codes.py

> Canonical error CODE taxonomy — Phase 0 item 2. All reliability-relevant failures must log one of these codes as `CODE=<NAME>` so runs can be aggregated with: rg --no-ignore -o 'CODE=[A-Z_]+' logs/ | sort | uniq -c | sort -rn Severity guidance: - CRITICAL: wrong-data / wrong-submission risk path. - ERROR: operation actually failed. - WARNING: recoverable anomaly / weak-evidence path. - INFO/DEBUG…

Generated structural note. Source file is authoritative: `apps/observability/codes.py` (sha256 `4a5c03e02c62bc0e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/codes.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4037 bytes |
| Source sha256 | `4a5c03e02c62bc0e7329720e09445e0b8f528198289551b0770ea55f72cfb446` |

## Entry points

- `ErrorCode` (public_class, line 18)

## Classes

- `ErrorCode` (line 18) — inherits str, Enum

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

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

